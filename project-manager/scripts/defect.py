"""Read-only check of one defect's evidence and handoffs. No network or dispatch."""
import argparse
import json
import sys
import unicodedata
from pathlib import Path


def text(value):
    return isinstance(value, str) and bool(value.strip())


def require(item, *fields):
    if not isinstance(item, dict):
        raise ValueError("记录须为对象")
    missing = [key for key in fields if not text(item.get(key))]
    if missing:
        raise ValueError("缺少或无效的字段 " + ", ".join(missing))


def canonical(value):
    return " ".join(unicodedata.normalize("NFKC", value).split())


def check(record):
    require(record, "project", "id", "scope", "expected", "product", "engineering")
    product, dev = record["product"], record["engineering"]
    qa = record.get("qa")
    if qa is not None and not text(qa):
        raise ValueError("测试角色标识无效")
    if len({canonical(x) if x else None for x in (product, dev, qa)}) != 3:
        raise ValueError("角色不能共用同一会话")
    cases = record.get("cases")
    if (not isinstance(cases, list) or not cases or not all(map(text, cases))
            or len(set(map(canonical, cases))) != len(cases)):
        raise ValueError("复验清单必须包含不重复的原场景和关联检查")
    rounds = record.get("rounds")
    if not isinstance(rounds, list) or not rounds:
        raise ValueError("保留首轮和后续各轮记录")
    if "requireQA" in record and not isinstance(record["requireQA"], bool):
        raise ValueError("requireQA 须为布尔值")
    seen = set()
    evidence = set()
    legacy = False

    def unique(value, used, label):
        key = canonical(value)
        if key in used:
            raise ValueError(label + "不能重复使用")
        used.add(key)

    history = []
    restartable = {"已退回", "已闭环", "已核准关闭，待回传", "已回传，待同步"}

    def handoff(item, recipient, build, action, number):
        nonlocal legacy
        if not isinstance(item, dict):
            return "待核实发送权限和回执"
        require(item, "to", "build")
        if item.get("from", product) != product:
            raise ValueError("派发方与总控不符")
        if item["to"] != recipient or item["build"] != build:
            raise ValueError("接收方或版本不符")
        if not text(item.get("receipt")):
            return "发送状态待核对，勿盲目重发"
        unique(item["receipt"], seen, "发送回执")
        ack = item.get("ack")
        if text(ack):
            unique(ack, seen, "接收确认")
            legacy = True
            return None
        if ack is None or ack == "":
            return "已发出，待接收方确认"
        require(ack, "id", "by", "action", "receipt", "project", "defect", "build")
        expected = dict(by=recipient, action=action, receipt=item["receipt"],
                        project=record["project"], defect=record["id"], build=build)
        if (type(ack.get("round")) is not int or ack["round"] != number
                or any(ack[k] != v for k, v in expected.items())):
            raise ValueError("接收确认与项目、编号、轮次、动作、接收人或回执不匹配")
        unique(ack["id"], seen, "接收确认")
        return None

    def round_state(i, step):
        build = step.get("build")
        if not text(build) or not text(step.get("selfTest")):
            return ("已重开" if i > 1 else "待修复", "核实研发接收、提交与自测通过证据")
        if not text(step.get("accepted")):
            return ("待研发确认", "核实研发发现并承接或已收到修复任务")
        if canonical(build) == canonical(step["failedBuild"]):
            raise ValueError("修复版本和失败版本相同，请区分构建、配置或测试修订")
        if step.get("selfPassed") is not True:
            return ("待自测通过", "核对研发自测结论和修复提交")
        unique(step["selfTest"], evidence, "研发自测证据")
        verifier = step.get("verifier")
        if verifier is None:
            return ("待独立复验", "核实测试负责人及授权")
        if verifier == product:
            if record.get("requireQA", False) is not False:
                return ("待独立复验", "须由独立测试会话执行，不可总控代验")
            if not text(step.get("fallback")):
                return ("待独立复验", "说明总控代验依据，核对是否允许代验")
        elif verifier == qa:
            pending = handoff(step.get("dispatch"), qa, build, "dispatch", i)
            if pending:
                return ("待派发核实", pending)
        else:
            raise ValueError("复验方不匹配或由研发自验")
        run = step.get("test")
        if run is None:
            return ("待独立复验", "读取复现与关联回归结果")
        require(run, "build", "by", "environment", "evidence")
        if run["by"] != verifier or run["build"] != build:
            raise ValueError("复验执行方或版本与任务不一致")
        unique(run["evidence"], evidence, "复验证据")
        if run.get("isolated") is not True:
            return ("待独立复验", "核实隔离条件，禁止占用现场或研发资源")
        results = run.get("results")
        if not isinstance(results, dict) or any(
                k not in cases or v not in ("pass", "fail", "blocked") for k, v in results.items()):
            raise ValueError("场景或结论无效，请核对复验清单")
        if "fail" in results.values():
            require(run, "actual")
            if "approval" in step:
                raise ValueError("失败轮次不能签署通过")
            if "feedback" in step or "sync" in step:
                raise ValueError("失败轮次不能回传关闭或同步")
            pending = handoff(step.get("return"), dev, build, "return", i)
            if pending:
                return ("复验失败，待退回", pending)
            return "已退回", "原编号开下一轮，保留失败版本与复现证据"
        if any(results.get(case) != "pass" for case in cases):
            return ("待补证", "缺项或环境受限，暂不判定通过或失败")
        approval = step.get("approval")
        if approval is None:
            return ("待总控核准", "复核指定版本、原始结果与未验边界")
        require(approval, "by", "build", "evidence", "limits", "at")
        if approval["by"] != product or approval["build"] != build:
            raise ValueError("仅产品总控可核准本次受验版本")
        decision = approval.get("decision")
        if decision == "reject":
            require(approval, "reason")
            if "feedback" in step or "sync" in step:
                raise ValueError("产品退回不能同时回传关闭或同步")
            pending = handoff(step.get("return"), dev, build, "return", i)
            if pending:
                return "验收拒绝，待退回", pending
            return "已退回", "保留测试通过记录和产品拒绝原因，按原编号再修"
        if decision == "defer":
            if any(k in step for k in ("feedback", "sync", "return")):
                return "待总控核准", "暂缓决定优先，请核对冲突的回传或退回记录"
            return "待总控核准", "暂缓，保留待决条件，不关闭或重复派发"
        if decision != "close" or "return" in step:
            raise ValueError("核准决定无效或与退回冲突")
        pending = handoff(step.get("feedback"), dev, build, "feedback", i)
        if pending:
            return ("已核准关闭，待回传", pending)
        sync = step.get("sync")
        if sync is None:
            return ("已回传，待同步", "核对研发更新的工程记录和版本")
        require(sync, "by", "build", "record", "readback")
        if sync["by"] != dev or sync["build"] != build:
            raise ValueError("同步记录归属或受验版本不符")
        if sync.get("consistent") is not True:
            return ("已回传，待同步", "核对工程记录与核准结论不一致的部分")
        return "已闭环", "仅覆盖核准范围，复发沿用原编号追加轮次"

    for i, step in enumerate(rounds, 1):
        require(step, "failedBuild", "failure", "repro")
        if i > 1:
            require(step, "reason")
            if history[-1]["state"] not in restartable:
                raise ValueError("前一轮未退回或核准，不能跳过")
            if history[-1]["state"] == "已退回" and step["failedBuild"] != history[-1]["build"]:
                raise ValueError("再修须关联上轮复验失败的版本")
        state, action = round_state(i, step)
        history.append({"round": i, "build": step.get("build"), "state": state})
    if legacy and state == "已闭环":
        state, action = "待核对历史确认", "旧文本回执只供追溯，核实原始接收记录后补齐结构化确认"
        history[-1]["state"] = state
    return {"legacy": legacy, "project": record["project"], "id": record["id"], "scope": record["scope"],
            "history": history, "state": state, "next": action, "complete": state == "已闭环"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON 文件路径，或 - 从标准输入读取")
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    try:
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        result = check(json.loads(raw))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(args.require_complete and not result["complete"])


if __name__ == "__main__":
    sys.exit(main())
