"""Preview a project, or create missing management documents without replacing files."""
import argparse
import json
import re
import subprocess
from pathlib import Path

from intake import PRIVATE, inventory, markdown


def git_info(root):
    directory = next(p for p in (root, *root.parents) if p.is_dir())

    def read(*args):
        result = subprocess.run(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-c",
             "core.quotePath=false", "-C", str(directory), *args],
            capture_output=True, text=True, errors="replace", timeout=12,
        )
        return result.stdout.strip() if result.returncode == 0 else None

    try:
        top = read("rev-parse", "--show-toplevel")
        if not top:
            if any((p / ".git").exists() or (p / ".git").is_symlink()
                   for p in (directory, *directory.parents)):
                return {"error": "无法核实 Git 根目录"}
            return None
        if Path(top).resolve() != root:
            return {"parent": top}
        dirty = read("status", "--porcelain=v1", "--untracked-files=normal", "--ignore-submodules=all")
        return {"head": read("rev-parse", "--verify", "HEAD"),
                "branch": read("branch", "--show-current"),
                "changes": None if dirty is None else len(dirty.splitlines())}
    except (OSError, subprocess.TimeoutExpired):
        return {"error": "Git 状态未核实"}


def documents(root):
    patterns = {
        "readme": r"^readme([._-]|$)",
        "manual": "使用说明|用户手册|操作指南|快速开始|user.guide|manual|quickstart",
        "brief": "项目总纲|项目概览|产品愿景|charter|overview",
        "baseline": "产品基线|需求规格|产品设计|产品需求|baseline|^prd|specification",
        "acceptance": "验收矩阵|需求与验收|验收清单|acceptance",
        "progress": "开发进度|研发进度|进度记录|progress|status",
        "plan": "开发计划|研发计划|路线图|roadmap|backlog",
        "guide": "工程开发指南|开发指南|contributing|development-guide",
        "recovery": "新会话|会话恢复|session-recovery|handoff",
    }
    found = {key: [] for key in patterns}
    for directory in (root, root / "docs", root / "docs/project-management"):
        if not directory.is_dir() or directory.is_symlink() or directory.resolve() != directory:
            continue
        if directory != root and any(
                (p / ".git").exists() or (p / ".git").is_symlink()
                for p in (root / "docs", directory)):
            continue
        try:
            files = sorted(directory.iterdir())
        except OSError:
            continue
        for f in files:
            if f.name.startswith(".") or PRIVATE.search(f.name) or any(ord(c) < 32 for c in f.name):
                continue
            if f.suffix.lower() != ".md" or f.is_symlink() or not f.is_file():
                continue
            for key, pattern in patterns.items():
                if re.search(pattern, f.stem, re.I):
                    found[key].append(str(f.relative_to(root)))
    return {key: values for key, values in found.items() if values}


def templates(name, objective):
    return {
        "项目总纲.md": f"""# {name} 项目总纲

当前目标（用户描述）

{objective}

状态为立项草案。确认前不作为冻结基线。

| 需确认 | 记录 |
|---|---|
| 用户和使用场景 | 待核对 |
| 首版范围、明确排除项 | 待核对 |
| 成功标准与实际验收人 | 待核对 |
| 已批准基线、版本、日期和依据 | 待确认 |

## 决策与范围变化

记录日期、决定人、选择、原因、受影响的需求和生效版本。保留原决定，后续变更另记。
""",
        "需求与验收.md": f"""# {name} 需求与验收

每项需求使用稳定编号。先确认用户任务、期望结果、失败边界和验收方法，再安排实现。

| 编号 | 用户任务和价值 | 范围、优先级 | 批准依据 | 可复验标准 | 当前状态 |
|---|---|---|---|---|---|

## 验收记录

| 需求编号 | 构建或提交 | 环境与验证步骤 | 实测结果及证据 | 技术验收 | 独立验收 | 用户确认和限制 |
|---|---|---|---|---|---|---|

分别标明未验证、模拟、实机与客户结论。复验追加记录，保留原失败证据。
""",
        "研发进度.md": f"""# {name} 研发进度

当前阶段为立项。下一步由产品总控核实首个用户任务、边界和验收条件。

| 需求编号 | 阶段与顺序 | 责任角色 | 进展与依赖 | 提交和验证记录 | 风险、下一步与完成条件 |
|---|---|---|---|---|---|

## 工程指南

实现后填写可复验的安装、启动、停止、测试与回退命令，注明环境隔离、数据边界和凭据获取方式。不要保存密钥。
""",
        "会话恢复.md": f"""# {name} 会话恢复

先读项目约定、[项目总纲](项目总纲.md)及已批准的基线，再读[需求与验收](需求与验收.md)和[研发进度](研发进度.md)。路径和基线失效时先查证。

1. 核对当前仓库、分支、提交、未提交改动归属与正在执行的工作。
2. 在当前项目查找「{name} · 产品总控」与「{name} · 研发总控」。确认真实分工、有效授权和当前任务，避免重复创建、并发写入或重复派发。
3. 核对未结需求、阻碍、复验条件及下一步，区分旧版证据与本版结果。
4. 发生会话更换时，核实旧会话停止写入、授权对象、提醒绑定与检查位置。不得从本文件推定授权。
""",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("new", "adopt", "live"))
    parser.add_argument("root", type=Path)
    parser.add_argument("--name", required=True)
    parser.add_argument("--format", choices=("json", "markdown"), default="json",
                        help="接管和维护可输出 Markdown 盘点草稿")
    parser.add_argument("--objective", default="")
    parser.add_argument("--apply", action="store_true", help="仅在新项目生成管理文档")
    args = parser.parse_args()
    name = args.name.strip()
    if not name or len(name) > 80 or any(ord(c) < 32 for c in name):
        parser.error("项目名应为简短的单行文本")
    path = args.root.expanduser().absolute()
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        parser.error("请指定真实项目目录")
    root = path.resolve()
    if root == Path(root.anchor) or root == Path.home().resolve():
        parser.error("不能以磁盘根目录或用户主目录作为项目")
    if args.mode != "new" and not root.is_dir():
        parser.error("接管目录不存在")
    if args.mode != "new" and args.apply:
        parser.error("接管仅盘点。按既有结构补齐经确认的缺口")
    if args.mode == "new" and args.format != "json":
        parser.error("新建模式使用 JSON 输出")
    git = git_info(root)
    docs = documents(root)
    result = dict(name=name, root=str(root), mode=args.mode, git=git, documents=docs,
                  created=[], existing=[], preview=not args.apply)
    if args.mode == "new":
        objective = args.objective.strip()
        if not objective:
            parser.error("新项目需要 --objective")
        if git and (git.get("head") or git.get("parent") or git.get("error")):
            parser.error("发现已有版本、上级仓库或 Git 状态未知，请先按 adopt 盘点")
        files = templates(name, objective)
        folder = root / "docs"
        allowed = {"docs", ".git", ".gitignore", ".DS_Store"}
        if root.exists() and any(p.name not in allowed for p in root.iterdir()):
            parser.error("目录已有其他内容，请使用 adopt，保留原工程")
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            parser.error("docs 必须是项目内的普通目录")
        if folder.exists() and any(p.name not in files or p.is_symlink() or not p.is_file()
                                   for p in folder.iterdir()):
            parser.error("已有文档或链接，请使用 adopt")
        pending = []
        for filename, content in files.items():
            dest = folder / filename
            if dest.exists():
                if dest.read_text(encoding="utf-8") != content:
                    parser.error("已有内容不同，请使用 adopt 核对，原文件未覆盖")
                result["existing"].append(filename)
            else:
                pending.append(filename)
        result["planned"] = pending
        if args.apply:
            folder.mkdir(parents=True, exist_ok=True)
            for filename in pending:
                with (folder / filename).open("x", encoding="utf-8") as out:
                    out.write(files[filename])
                result["created"].append(filename)
            result["documents"] = documents(root)
    else:
        result["inventory"] = inventory(root)
        if args.mode == "live":
            result["delivery_check"] = "先核对在用版本、健康信号、授权与回退条件。未访问线上系统。"
        if args.format == "markdown":
            print(markdown(result))
            return
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
