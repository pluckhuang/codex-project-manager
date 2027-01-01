"""Read-only comparison of checkpoints and current, explicitly collected metadata."""
from pathlib import Path
import subprocess

from intake import PRIVATE, SKIP
from registry import read


def changes(root, git, saved):
    """Use bounded changes only when the saved commit belongs to this clean branch."""
    cp = saved.get("checkpoint", {})
    old = cp.get("head")
    if not old:
        return {"mode": "full", "reason": "尚无已核实的提交检查点"}
    if (not git or not git.get("branch") or git["branch"] != cp.get("branch")
            or not git.get("head") or git.get("changes") != 0):
        return {"mode": "full", "reason": "分支、工作区或版本状态变化，重查证据"}
    new = git["head"]

    def run(*args):
        return subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), *args],
            capture_output=True, check=True, timeout=10).stdout

    try:
        if old == new:
            paths = []
            commits = []
        else:
            run("merge-base", "--is-ancestor", old, new)
            commits = run("rev-list", "--max-count=21", old+".."+new).decode().splitlines()
            if len(commits) > 20:
                return {"mode": "full", "reason": "超过 20 次提交，重新盘点"}
            paths = [p for p in run("diff", "--no-ext-diff", "--no-renames",
                                    "--name-only", "-z", old, new, "--").decode(
                                        errors="replace").split("\0") if p]
        if len(paths) > 60:
            return {"mode": "full", "reason": "超过 60 项文件变化，重新盘点"}
        visible = [p for p in paths if p.isprintable() and not PRIVATE.search(p)
                   and not any(x.startswith(".") or x.lower() in SKIP for x in Path(p).parts)]
        return {"mode": "delta", "from": old, "to": new, "commits": commits,
                "paths": visible, "omitted": len(paths)-len(visible)}
    except (OSError, subprocess.SubprocessError):
        return {"mode": "full", "reason": "历史不可达、分叉或查询失败，请核对基线"}


def inspect_local(root, git):
    try:
        saved = read(str(root))
    except (ValueError, OSError, TypeError):
        return {"mode": "full", "reason": "本地索引不可用，需重新核实项目身份"}, {}, ["本地索引不可用"]
    issues = []
    cp = saved.get("checkpoint", {})
    if not saved.get("projectId"):
        issues.append("尚无本地绑定，先从客户端核实，不能直接判定缺少角色")
    if saved.get("pending"):
        issues.append("有创建回执待核实，勿重建")
    if cp.get("open"):
        issues.append("有待办，按编号核实最新轮次")
    if not git or not git.get("head"):
        issues.append("未确认 Git 版本")
    if git and git.get("changes") != 0:
        issues.append("工作区有变化或状态未知，核对归属")
    return changes(root, git, saved), saved, issues


def review_facts(saved, facts):
    """Compare optional live observations. Never persist or infer permission from them."""
    if not isinstance(facts, dict):
        raise ValueError("自检输入必须是对象")
    problems = []
    if not facts:
        return ["会话状态、授权、调度与真实执行记录仍需客户端核实"]
    if (not saved.get("projectId") or facts.get("projectId") != saved["projectId"]
            or facts.get("root") != saved["root"] or facts.get("hostId") != "local"):
        return ["客户端项目、主机或目录与登记不符，不合并外部状态"]
    if any(not isinstance(facts.get(key, {}), dict) for key in ("roles", "authorized")):
        raise ValueError("角色与授权需提供映射")
    roles = saved["roles"]
    if not roles:
        problems.append("无已登记角色，核对真实项目清单")
    if facts.get("duplicates"):
        problems.append("存在同职责会话，请核实当前负责人")
    if facts.get("deliveryMissing"):
        problems.append("存在待核对的派发或关闭回执")
    if facts.get("unverified"):
        problems.append("有验收证据未核实版本或适用范围")
    cp = saved.get("checkpoint", {})
    for key, identifier in roles.items():
        current = facts.get("roles", {}).get(key, {})
        if not isinstance(current, dict) or current.get("id") != identifier:
            problems.append(key + " 绑定未核实或已变化")
        elif current.get("status") not in ("active", "idle"):
            problems.append(key + " 状态待核实")
    for key in ("engineering", "qa"):
        if key in roles and facts.get("authorized", {}).get(key) != roles[key]:
            problems.append(key + " 的直接发送授权待核实")
    if "returnTargets" in facts:
        targets = facts["returnTargets"]
        if not isinstance(targets, dict):
            raise ValueError("回传授权需提供发送角色到总控的映射")
        for key, target in targets.items():
            if key == "product" or key not in roles or not roles.get("product") or target != roles["product"]:
                problems.append(key + " 的回传授权或总控绑定待核实")
    for field, label in (("baseline", "产品基线"), ("phase", "阶段")):
        if field in cp and facts.get(field) != cp[field]:
            problems.append(label + "变化或未核实")
    expected = facts.get("expectedIntervalMinutes")
    if expected is not None and (type(expected) is not int or expected <= 0):
        raise ValueError("项目兜底周期需为正整数分钟")
    schedules = facts.get("schedules")
    if not isinstance(schedules, list):
        problems.append("定期检查未核实")
    elif len(schedules) > 1:
        problems.append("疑似重复调度，请核对实际接收方和周期")
    elif schedules:
        task = schedules[0]
        if (not isinstance(task, dict) or not roles.get("product")
                or task.get("target") != roles["product"]
                or ("schedule" in cp and task.get("id") != cp["schedule"])):
            problems.append("调度标识或绑定会话不符")
        elif task.get("status") != "ACTIVE":
            problems.append("任务未启用或状态未知")
        elif task.get("lastResult") != "completed":
            problems.append("未见最近一次成功执行的证据")
        if expected is not None and isinstance(task, dict):
            actual = task.get("intervalMinutes")
            if type(actual) is not int or actual != expected:
                problems.append("定期检查周期与项目约定不符或未核实")
    elif "schedule" in cp or facts.get("scheduleExpected") is True or expected is not None:
        problems.append("未找到登记的定时任务")
    return problems
