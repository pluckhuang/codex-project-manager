"""Local project metadata. File locks protect transactions, claims span external calls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import time
from urllib.parse import unquote


ROLES = {"product", "engineering", "qa", "ux", "productDesign",
         "frontend", "backend", "ai", "delivery"}


def token(x):
    if not isinstance(x, str) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,180}", x):
        raise ValueError("标识无效")
    return x


def location(root):
    home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex")
    if not home.is_absolute() or not Path(root).is_absolute() or Path(root).resolve() != Path(root):
        raise ValueError("目录必须是已核实的绝对路径")
    directory = home / "project-manager"
    if directory.is_symlink() or directory.resolve().is_relative_to(Path(root)) or Path(root).is_relative_to(directory.resolve()):
        raise ValueError("本地注册表必须位于项目之外")
    return directory / (hashlib.sha256(os.fsencode(root)).hexdigest() + ".json")


def read(root, project_id=None):
    path = location(root)
    if path.is_symlink():
        raise ValueError("注册表不能是链接")
    if not path.exists():
        return {"root": root, "roles": {}, "pending": {}, "revision": 0}
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or data.get("root") != root
            or data.get("hostId") != "local" or data.get("schema") != 1
            or (project_id is not None and data.get("projectId") != project_id)):
        raise ValueError("注册表项目不匹配，请先核对迁移或重建记录")
    token(data.get("projectId"))
    if not isinstance(data.get("revision"), int) or data["revision"] < 1:
        raise ValueError("注册表版本异常")
    for key in ("roles", "pending"):
        if not isinstance(data.get(key), dict) or set(data[key]) - ROLES:
            raise ValueError("角色索引损坏")
    for value in data["roles"].values():
        token(value)
    if len(set(data["roles"].values())) != len(data["roles"]):
        raise ValueError("角色索引重复")
    for row in data["pending"].values():
        if not isinstance(row, dict):
            raise ValueError("待核对记录损坏")
        token(row.get("request"))
        if "id" in row:
            token(row["id"])
    if "checkpoint" in data:
        checkpoint(data["checkpoint"])
    return data


def checkpoint(raw):
    if not isinstance(raw, dict):
        raise ValueError("检查点格式无效")
    out = {}
    if raw.get("head") is not None:
        if not isinstance(raw["head"], str) or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", raw["head"]):
            raise ValueError("需要完整的 Git 提交号")
        out["head"] = raw["head"]
    for key in ("branch", "baseline", "phase", "schedule"):
        if key in raw:
            value = raw[key]
            if not isinstance(value, str) or not 0 < len(value) <= 180 or not value.isprintable():
                raise ValueError("检查点字段无效")
            out[key] = value
    for key in ("open", "receipts"):
        if key in raw:
            if not isinstance(raw[key], list) or len(raw[key]) > 200:
                raise ValueError("检查点列表无效")
            out[key] = [token(v) for v in raw[key]]
    if "turns" in raw:
        if not isinstance(raw["turns"], dict) or set(raw["turns"]) - ROLES:
            raise ValueError("会话检查位置无效")
        out["turns"] = {k:token(v) for k,v in raw["turns"].items()}
    if not out or set(raw) != set(out):
        raise ValueError("检查点仅限版本、阶段、会话位置及待办标识")
    return out


def change(data, q):
    op = q["op"]
    roles, pending = data["roles"], data["pending"]
    if op == "checkpoint":
        if q.get("revision") != data["revision"]:
            raise ValueError("检查点已更新，请重新读取后合并")
        data["checkpoint"] = checkpoint({**data.get("checkpoint", {}), **checkpoint(q.get("values"))})
        return {"saved": True}

    key = q.get("role")
    if not isinstance(key, str) or key not in ROLES:
        raise ValueError("角色无效")
    if op == "claim":
        if key in roles or key in pending:
            return {"claimed": False}
        request = secrets.token_hex(16)
        pending[key] = {"request": request, "created": int(time.time())}
        return {"claimed": True, "request": request}
    if op == "forget":
        # Only after the caller verifies that there is no active creation or writer.
        current = pending[key]["request"] if key in pending else roles.get(key)
        if not current or q.get("expected") != current or q.get("revision") != data["revision"]:
            raise ValueError("原绑定或检查位置已变化")
        roles.pop(key, None)
        pending.pop(key, None)
        data.pop("checkpoint", None)  # new role ownership requires a full recheck
        return {"forgotten": True}
    if op not in ("receipt", "bind"):
        raise ValueError("不支持的操作")
    thread = token(q.get("threadId"))
    if any(v == thread and k != key for k,v in roles.items()):
        raise ValueError("会话已绑定其他角色")
    active = pending.get(key)
    if active:
        if active["request"] != q.get("request") or active.get("id", thread) != thread:
            raise ValueError("未匹配原申请或回执")
        active["id"] = thread
    elif q.get("request") or op == "receipt":
        raise ValueError("申请已失效")
    if op == "bind":
        if key in roles and roles[key] != thread:
            raise ValueError("已有不同绑定，请核实后再更换")
        roles[key] = thread
        pending.pop(key, None)
    return {"saved": True}


def execute(q):
    if not isinstance(q, dict) or q.get("hostId") != "local":
        raise ValueError("仅处理已核实的本机项目")
    root, project_id = q["root"], token(q["projectId"])
    if q["op"] == "read":
        return read(root, project_id)
    import fcntl
    path = location(root)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with os.fdopen(os.open(path.with_suffix(".lock"), os.O_CREAT | os.O_RDWR |
                           os.O_NOFOLLOW, 0o600), "r+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        data = read(root, project_id)
        result = change(data, q)
        if result.get("claimed") is False:
            return result
        data.update(schema=1, hostId="local", projectId=project_id,
                    revision=data["revision"]+1, updated=int(time.time()))
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                        delete=False) as tmp:
            json.dump(data, tmp, ensure_ascii=False)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, path)
        result["revision"] = data["revision"]
        return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--encoded", help="URL-encoded JSON from the local desktop adapter")
    args = cli.parse_args()
    try:
        import sys
        request = json.loads(unquote(args.encoded) if args.encoded else sys.stdin.read())
        print(json.dumps(execute(request), ensure_ascii=False))
    except (KeyError, OSError, TypeError, ValueError, ImportError) as exc:
        cli.error(str(exc))
