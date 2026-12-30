"""Bounded, filename-only evidence discovery for an existing project."""
import os
import re
from collections import deque
from pathlib import Path

AREAS = {
    "product": ("产品", "核实目标用户、批准范围、版本与业务结果，标注未确认的推断"),
    "design": ("设计", "对照设计版本、真实界面、交互状态和不同终端，注明缺失的设计依据"),
    "engineering": ("研发", "追踪入口、接口、权限、持久化、依赖及技术债，区分真实链路与占位实现"),
    "testing": ("测试", "区分用例与执行结果，核对环境、版本、失败记录和可复现性"),
    "delivery": ("交付", "核对制品、运行版本、配置、数据迁移、监控和回退证据"),
}
SKIP = {
    "node_modules", "__pycache__", "target", "dist", "vendor", "build", "coverage",
    "venv", "env", "out", "deriveddata", "cache", "tmp", "temp", "logs", "pods",
    "secrets", "credentials", "backups", "dumps", "private", "uploads", "密钥", "备份",
}
PRIVATE = re.compile(
    r"secret|password|credential|passwd|private[_-]?key|access[_-]?token|api[_-]?key|"
    r"口令|密码|令牌|凭据|\.env(?:\.|$)|\.(?:pem|p12|key|keystore|pfx|db|sqlite3?|dump|log)$", re.I)
CODE = {
    ".py", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".go", ".rs", ".swift", ".php", ".rb",
    ".c", ".cpp", ".java", ".kt", ".dart", ".vue", ".svelte", ".cs", ".sql", ".proto",
}
MANIFESTS = {
    "package.json", "go.mod", "pyproject.toml", "requirements.txt", "cargo.toml",
    "pom.xml", "build.gradle", "composer.json", "gemfile", "pubspec.yaml", "makefile",
}
TEST = re.compile(r"(^|[/_.-])(tests?|specs?|checks|e2e|qa|junit|pytest|playwright|cypress)([/_.-]|$)|测试|验收|验证")
DEPLOY = re.compile(
    r"(^|/)(deploy(ment)?|ops|infra|releases?|k8s|helm|runbooks?|workflows|terraform)([/_.-]|$)|"
    r"dockerfile|docker-compose|compose\.ya?ml|changelog|jenkinsfile|\.tf$|\.service$|交付|上线|部署|回滚|回退|还原|发布")
DESIGN = re.compile(r"(^|/)(designs?|figma|wireframes?|mockups?|prototypes?|screenshots?|storybook|ux|ui)([/_.-]|$)|原型|交互|设计稿|视觉|线框|截图|效果图|页面设计")
PRODUCT = re.compile(r"(^|/)(prd|readme|product|requirements|roadmap|user.stories|backlog|specification|decisions?|baseline)([/_.-]|$)|需求|基线|项目总纲|产品|用户故事|路线图|决策")


def asset_type(path):
    name = path.name.lower()
    text = path.as_posix().lower()
    ext = path.suffix.lower()
    if re.search(r"(^|/)(models?|.*_models|third.party|external|weights)/", text) or ext in {
            ".pt", ".onnx", ".safetensors", ".gguf", ".ckpt"}:
        return "dependency"
    if ext in {".wav", ".flac", ".mp3", ".ogg", ".m4a", ".mp4", ".mov", ".aac"}:
        return "media"
    if re.search(r"(^|/)(fixtures?|testdata|samples?)/", text) and ext not in CODE:
        return "fixture"
    if ext in {".md", ".pdf", ".rst", ".txt"} and re.search(
            r"使用说明|用户手册|操作指南|快速开始|user.guide|manual|quickstart", name):
        return "manual"
    if ext in {".command", ".bat", ".cmd"} or (ext in {".sh", ".ps1", ".zsh", ".py"}
            and re.match(r"^(install|deploy|launch|bootstrap|start|setup|启动|安装)([_.-]|$)", name)
            and not ("src" in path.parts or name in {"setup.py","start.py"})):
        return "launcher"
    if ext in CODE | {".sh", ".zsh", ".ps1"} and (
            TEST.search(text) or re.match(r"^check[_-].+", name)
            or name.endswith(("test.java", "test.kt", "test.cs"))):
        return "testCode"
    if ext in {".xml", ".json", ".html", ".md"} and (
            TEST.search(text) or re.search(r"results?|报告|report", name)):
        return "testReport"
    return None


def classify(path):
    text = path.as_posix().lower()
    file = path.name.lower()
    ext = path.suffix.lower()
    tags = set()
    asset = asset_type(path)
    if asset in ("dependency", "media", "fixture"):
        return tags
    if asset == "launcher":
        return {"delivery"}
    if asset == "manual":
        return {"product"}
    if asset == "testCode":
        return {"testing"}
    if PRODUCT.search(text) and file not in MANIFESTS:
        tags.add("product")
    if DESIGN.search(text) or ext in {".fig", ".sketch", ".xd", ".pen", ".html", ".css"}:
        tags.add("design")
    if asset == "testReport" or TEST.search(text):
        tags.add("testing")
    if DEPLOY.search(text) or file == ".gitlab-ci.yml":
        tags.add("delivery")
    if (file in MANIFESTS or (ext in CODE and "testing" not in tags)
            or re.search(r"openapi|swagger|architecture|架构|接口|迁移", text)):
        tags.add("engineering")
    return tags


def inventory(root, max_entries=10000, max_depth=7, sample=8):
    """Do not open candidate files, enter nested repositories, or follow links."""
    result = {key: dict(count=0, paths=[]) for key in AREAS}
    assets = {}
    pending = deque([(root, 0)])
    stats = dict(seen=0, excluded=0, unreadable=0, nested=0, depth_limit=0, truncated=False)
    while pending:
        directory, depth = pending.popleft()
        try:
            with os.scandir(directory) as entries:
                batch = []
                for entry in entries:
                    if stats["seen"] >= max_entries:
                        stats["truncated"] = True
                        break
                    stats["seen"] += 1
                    batch.append(entry)
                for entry in sorted(batch, key=lambda e: e.name):
                    name = entry.name
                    if (entry.is_symlink() or name.lower() in SKIP or PRIVATE.search(name)
                            or (name.startswith(".") and name not in {".github", ".gitlab-ci.yml", ".storybook"})
                            or any(ord(c) < 32 for c in name)):
                        stats["excluded"] += 1
                        continue
                    path = Path(entry.path)
                    if entry.is_dir(follow_symlinks=False):
                        if depth >= max_depth:
                            stats["depth_limit"] += 1
                        elif (path / ".git").exists() or (path / ".git").is_symlink():
                            stats["nested"] += 1
                        else:
                            pending.append((path, depth + 1))
                    elif entry.is_file(follow_symlinks=False):
                        rel = path.relative_to(root)
                        asset = asset_type(rel)
                        if asset:
                            counts = assets.setdefault(asset, {"count": 0, "paths": []})
                            counts["count"] += 1
                            if asset not in {"media", "dependency", "fixture"} and len(counts["paths"]) < sample:
                                counts["paths"].append(str(rel))
                        for tag in classify(rel):
                            area = result[tag]
                            area["count"] += 1
                            if len(area["paths"]) < sample:
                                area["paths"].append(str(rel))
        except OSError:
            stats["unreadable"] += 1
        if stats["truncated"]:
            break
    return dict(areas=result, assets=assets, scan=stats, note="仅为文件名线索，未判定范围、实现、测试通过或上线。未发现线索不代表缺失。")


def markdown(data):
    """Render a draft only. Review judgments require independent evidence."""
    def escape(value):
        return re.sub(r'([\\|\[\]*<>_!~\x60])', r'\\\1', str(value))

    git = data["git"] or {}
    source = data["inventory"]
    lines = [
        f'# {escape(data["name"])} 接管盘点草稿', '',
        '本次为只读文件盘点。下表需要按用户任务核实后再形成结论。',
        '', f'目录 {escape(data["root"])}',
        f'分支 {escape(git.get("branch") or "未核实")}，提交 {escape(git.get("head") or "未核实")}，'
        f'工作区变化条目 {git["changes"] if git.get("changes") is not None else "未知"}。',
    ]
    if "delivery_check" in data:
        lines.append(data["delivery_check"])
    if git.get("parent") or git.get("error"):
        lines.append('Git 边界待核实。' + escape(git.get("parent") or git.get("error")))
    lines += ['', '## 五项核对', '', '| 维度 | 候选数量 | 下一步 |', '|---|---:|---|']
    for key, (label, question) in AREAS.items():
        lines.append(f'| {label} | {source["areas"][key]["count"]} | {question} |')
    lines += ['', source['note'], '']
    for key, area in source["areas"].items():
        if area["paths"]:
            lines.append('### ' + AREAS[key][0] + '候选')
            lines += ['- ' + escape(p) for p in area["paths"]]
            lines.append('')
    names = dict(testCode="测试代码", testReport="测试报告候选", media="媒体素材",
                 dependency="依赖与模型", fixture="测试样本", manual="用户说明", launcher="启动和安装")
    counts = [f"{names[key]} {value['count']}" for key, value in source.get("assets", {}).items()]
    if counts:
        lines += ["## 资产类型", "", " · ".join(counts), ""]
    stats = source["scan"]
    lines += [
        f'扫描 {stats["seen"]} 项，按规则排除 {stats["excluded"]} 项，'
        f'跳过嵌套仓库 {stats["nested"]} 个，未读目录 {stats["unreadable"]} 个，'
        f'超出深度 {stats["depth_limit"]} 个，数量截断{"是" if stats["truncated"] else "否"}。',
        '', '## 按用户任务追溯', '',
        '| 编号和用户任务 | 需求与批准依据 | 设计与状态 | 实现和数据 | 测试版本与结果 | 部署与回退 | 差距、负责人和复验条件 |',
        '|---|---|---|---|---|---|---|',
        '| 待核实 | 待核实 | 待核实 | 待核实 | 待核实 | 待核实 | 待核实 |',
        '', '## 接管决定', '',
        '- 已核实事实、推断、冲突与缺证据项分别记录。',
        '- 核对线上影响、阻断问题及可复用成果，提出一个最小可验收任务。',
        '- 记录用户确认范围、角色分工、暂停边界和下次复核条件。'
    ]
    return "\n".join(lines)
