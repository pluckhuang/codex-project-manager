"""Read-only V4 entry. Route an intent without executing project code or creating chats."""
import argparse
import json
import re
import sys
from health import inspect_local, review_facts
from pathlib import Path

from intake import inventory
from project import documents, git_info


CORE = ["engineering", "qa", "product"]
SHORTCUTS = {
    "auto": ("", "自动"),
    "health": ("自检", "管理自检", "健康检查", "项目自检"),
    "check": ("检查", "检查项目", "检查当前项目", "只读", "评审", "查进度", "预览"),
    "adopt": ("接管", "接手", "接管项目", "接管当前项目", "接手当前项目"),
    "resume": ("继续", "继续开发", "恢复开发", "继续研发"),
    "new": ("新建", "新建项目", "立项", "初始化"),
}
NEXT = {
    "delta": "从检查点核对新增变化、角色消息和未结事项",
    "empty": "确认首个用户任务，再创建项目草案",
    "missing": "确认目标目录与首个用户任务",
    "design": "先核对设计资产、关键交互和真实数据来源",
    "planning": "核实需求、批准依据和第一条验收标准",
    "source": "按用户任务核对实现、运行条件和版本证据",
    "records": "沿用已有记录，核对当前任务、版本和验收缺口",
    "live": "只读核实在用版本、影响范围与回退依据",
    "unknown": "先厘清现有资产和项目边界",
}


def intent_for(request):
    value = re.sub(r"^\$project-manager(?=\s|$)", "", request.strip(), flags=re.I)
    value = value.strip(" \n\t，。！？!?,.：:")
    for intent, variants in SHORTCUTS.items():
        if value == intent or value in variants:
            return intent
    # Do not guess whether long or negative text authorizes action.
    return "check"


def observe(root, git, live):
    if not root.is_dir():
        return "missing", {}, {}, {}
    if not live and not (git and git.get("head")) and all(
            item.name in {".git", ".gitignore", ".DS_Store"} for item in root.iterdir()):
        return "empty", {}, {}, {}
    docs = documents(root)
    inv = inventory(root)
    counts = {tag: area["count"] for tag, area in inv["areas"].items()}
    scan = inv["scan"]
    if live:
        stage = "live"
    elif ("progress" in docs and ("acceptance" in docs or "recovery" in docs)):
        stage = "records"
    elif counts["engineering"]:
        stage = "source"
    elif counts["design"]:
        stage = "design"
    elif "baseline" in docs or "brief" in docs or counts["product"]:
        stage = "planning"
    else:
        stage = "unknown"
    return stage, docs, counts, scan


def plan(path, request="", name=None, objective="", live=False, full=False, facts=None):
    path = Path(path).expanduser().absolute()
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise ValueError("请核实真实项目目录")
    root = path.resolve()
    if root == Path(root.anchor) or root == Path.home().resolve():
        raise ValueError("请选择具体的项目目录")
    name = (name if name is not None else root.name).strip()
    if not name or len(name) > 80 or any(ord(c) < 32 for c in name):
        raise ValueError("项目名称无法安全识别")
    intent = intent_for(request)
    git = git_info(root)
    if git and (git.get("parent") or git.get("error")):
        return dict(preview=True, intent=intent, name=name, root=str(root), git=git,
                    stage="boundary", next="核对仓库根与当前目录，不能自动切换目录或嵌套新建")
    delta, saved, findings = inspect_local(root, git)
    fast = (intent in ("auto", "resume", "check") and not full and not live
            and delta["mode"] == "delta" and not saved.get("pending"))
    if fast:
        stage, docs, counts, scan = "delta", documents(root), {}, {}
    else:
        stage, docs, counts, scan = observe(root, git, live)
    guards = []
    if git and git.get("changes") != 0:
        guards.append("先核实改动归属，保留在办工作")
    if any(scan.get(k) for k in ("truncated", "depth_limit", "nested", "unreadable")):
        guards.append("盘点覆盖不全，核对未扫描范围")
    if counts.get("delivery") and not live:
        guards.append("有交付线索，是否上线仍待证据")
    next_step = NEXT[stage]
    if stage == "missing" and intent != "new":
        next_step = "核对现有项目位置，不能按新项目初始化"
    elif intent == "new" and (live or stage not in ("missing", "empty")):
        next_step = "保留现有项目，另选独立空目录或确认接管"
    elif stage in ("missing", "empty") and intent == "new" and objective.strip():
        next_step = "核实独立目录，预览新项目草案"
    elif intent == "resume" and stage not in ("missing", "empty"):
        next_step = "核对当前写入者、暂停指示、已批准任务与最后验证，再决定是否续推"
    elif intent == "check":
        next_step = "只读核对现状、证据、风险和下一步"
    result = dict(preview=True, intent=intent, name=name, root=str(root), stage=stage,
                  git=git, documents=docs, counts=counts, scan=scan, guards=guards, next=next_step)
    result["checkpoint"] = saved.get("checkpoint", {})
    result["registryRevision"] = saved.get("revision")
    result["inspection"] = delta if fast else {"mode":"full", "reason":delta.get("reason", "本次完整盘点")}
    if intent == "health":
        if stage == "missing":
            findings.append("项目目录不存在，核对迁移位置")
        result["health"] = findings + guards + review_facts(saved, {} if facts is None else facts)
        result["next"] = "只报告异常与未核实项，禁止自动修复"
    # The launcher never conveys authorization, even on a direct request to initialize.
    if root.is_dir() and (intent != "new" or stage == "empty"):
        result["collaboration"] = dict(
            name=name, root=str(root), entry=intent, roles=CORE.copy(), create=False,
            objective=" ".join(objective.split())[:800] or "按项目已有决定核对目标、进度与可验收的下一步",
        )
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("request", nargs="?", default="")
    cli.add_argument("--root", type=Path, default=Path.cwd())
    cli.add_argument("--name")
    cli.add_argument("--objective", default="")
    cli.add_argument("--live", action="store_true", help="仅在已有实际运行证据时指定")
    cli.add_argument("--full", action="store_true", help="忽略增量检查点，完整盘点")
    cli.add_argument("--facts", action="store_true", help="只读自检，从标准输入接收当前客户端元数据")
    args = cli.parse_args()
    if args.facts and intent_for(args.request) != "health":
        cli.error("--facts 仅用于自检")
    try:
        result = plan(args.root, args.request, args.name, args.objective, args.live, args.full,
                      json.load(sys.stdin) if args.facts else None)
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
