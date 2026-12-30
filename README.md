# Project Manager for Codex

[![GitHub Actions](https://github.com/pluckhuang/codex-project-manager/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/pluckhuang/codex-project-manager/actions/workflows/test.yml) · [English](README.en.md) · [安装](#安装) · [两分钟试用](#两分钟试用) · [MIT](LICENSE)

**从零启动新项目，或用一句话接手已有工程。** 你只和产品总控沟通。授权后，产品总控自动协调研发和独立测试，把验收结果带回来。

在 Codex 里输入这一行，就能先看看当前项目。

```text
$project-manager
```

默认只读。先告诉你**现在做到了哪一步、接下来做什么、还有什么需要你决定**。不用先记住角色名称、会话 ID 或一长串提示词。

## 两种起点

### 从零开始

在独立空目录里，说清谁要完成什么任务。

```text
$project-manager 新建一个库存项目，仓管员登记到货后，刷新页面仍能查到这笔记录。
```

Skill 从目标中提取首个用户任务，核对目录后准备四份文档，分别是项目总纲、需求与验收、研发进度、会话恢复。未确认的内容保留为草案。已有文件发生冲突时停止写入。

第一项验收可以很具体。**登记一件货物，刷新后仍能查到这笔记录。**至于单机保存还是多台设备共享，先由你决定，再安排实现。

### 接手已有项目

打开项目目录，输入一句话。

```text
$project-manager 接管
```

Skill 对照产品需求、设计稿、代码、测试和交付记录，保留原有目录、未提交的改动和正在进行的工作。即使只有原型、没有 PRD，也会把能确认的事实与推断分开。

例如，同样的库存项目已经有“保存成功”页面，开发者的测试也通过了。接管评审却可能给出这样的结论。

> **暂缓验收。** 现有用例只在同一个模块里写入和读取。重新加载模块，记录就丢了。
>
> **下一步**　保留失败样本，补做刷新回查和重复提交验证。

[在本机复现这个例子 ↓](#两分钟试用)

## 三会话自动协作

第一次需要独立验收时，可以直接说：

```text
$project-manager 复用现有会话，补建产品总控、研发总控和独立测试。先评审，不改代码。
```

```mermaid
flowchart LR
    U[你] -->|目标与决定| P[产品总控]
    P -->|已批准的任务| D[研发总控]
    D -->|修复提交与自测| P
    P -->|指定版本与复现场景| Q[独立测试]
    Q -->|独立证据| P
    P -->|退回修复或核准回传| D
    P -->|重要结果与待决事项| U
```

| 角色 | 负责什么 | 交付什么 |
|---|---|---|
| 产品总控 | 澄清范围、排优先级、派发、验收 | 你的决策项、核准范围和关闭记录 |
| 研发总控 | 实现、自测、修复、同步工程记录 | 可定位的提交、运行步骤和自测结果 |
| 独立测试 | 在隔离环境复现原问题，检查关联行为 | 指定版本的实测结果、失败证据和未验边界 |

完成必要授权后，你可以只在产品总控说“同意这个方案，安排研发，验收后告诉我”。总控核对在办事项后协调后续工作，避免你在几个窗口之间反复转述。

只说“接管”时先盘点。缺少会话才询问是否补建。小项目可以沿用两个总控，设计、前端、后端、算法和运维角色按需增加。[角色分工](project-manager/references/specialists.md)

> **运行条件**　聊天创建、跨会话发送和定时检查取决于客户端能力与实际授权。建立角色不会自动开启后台监督。需要定期跟进时，在产品总控中明确检查频率和停止条件。[授权与恢复](project-manager/references/continuity.md)

## 独立验收怎样防止误关

假设研发修好了刷新丢数据，独立测试发现重复提交会多记一件。

1. **失败退回。** 总控沿用原编号，附上失败版本和复现步骤。研发提交新版本，独立测试重新验证两条路径。
2. **通过后再核准。** 测试通过但用户流程仍不满足已批准需求，总控可以拒绝验收。环境不足时保留待验。
3. **核准后要回传。** 研发确认收到并同步工程记录，总控回读后才算闭环。只缺回执时先核实送达情况，不重跑整轮研发。
4. **复发可重开。** 保留原版本结论，按原编号追加新一轮。旧版本不会因为新版本通过而改判。

[完整缺陷流程](project-manager/references/defects.md) · [记录校验器](project-manager/references/defect-check.md)

## 安装

在支持 Skill 的 Codex 环境中发送下面这条安装指令。

```text
$skill-installer 请从 https://github.com/pluckhuang/codex-project-manager/tree/main/project-manager 安装 project-manager
```

<details>
<summary>手动安装 · macOS / Linux</summary>

只需安装 [project-manager/](project-manager/SKILL.md) 子目录。若目标位置已有同名 Skill，下面的命令会停止，保留旧版。

```sh
(
  set -eu
  git clone https://github.com/pluckhuang/codex-project-manager.git
  cd codex-project-manager
  dst="${CODEX_HOME:-$HOME/.codex}/skills/project-manager"
  mkdir -p "$(dirname "$dst")"
  mkdir "$dst"
  cp -R project-manager/. "$dst/"
)
```

打开目标项目，输入 `$project-manager`。若未识别，保存好工作后重新打开客户端。参阅 [Codex Skills 说明](https://learn.chatgpt.com/docs/build-skills)。

</details>

本地脚本使用 Python 3.10+ 标准库和 Git。自动建会话还需要本机 Codex 项目与会话工具、单一项目根目录以及 POSIX 文件锁。没有这些工具时，仍可以盘点本地项目并检查验收记录。

## 在产品总控里怎么说

**已建立团队后，日常只用产品总控。** 直接说下面第二列的话即可。第三列是可选的 Skill 写法，适合在新对话中明确调用项目管理流程。它们是自然语言提示，不是终端命令。

| 什么时候 | 直接对产品总控说 | 可选快捷写法 |
|---|---|---|
| 想知道工程做到哪了 | 这周交付了什么？有什么风险？ | `$project-manager 检查` |
| 怀疑会话或调度没在工作 | 看看独立测试绑对了吗，上次定时检查成功了吗？ | `$project-manager 自检` |
| 之前暂停，现在要恢复已批准的任务 | 继续做上次批准的入库功能，已经在跑的不要重复派发。 | `$project-manager 继续开发` |
| 一项功能首次交付 | 按原需求验收刷新回查和重复提交，核对这个构建。 | `$project-manager 验收 入库功能` |
| 已知缺陷提交了修复 | 复验 INV-7，在修复版本上重现原步骤，再测重复提交。 | `$project-manager 复验 INV-7` |
| 已关闭的问题在新版本复发 | INV-7 在 B4 又出现了，按原编号重开，保留之前的结论。 | `$project-manager 重开 INV-7` |

“检查”和“自检”只读。问题尚未关闭而复验失败时，沿原编号退回修复即可。新增需求另行评审。你也可以随时说“先只读，别派单”。

## 两分钟试用

在克隆后的仓库根目录体验两条路径。使用 Python 3、Git 和 Node.js，无需调用模型或连接业务项目。

**1. 从空目录预览立项。** 下面只创建一个临时空目录并预览四份文档的清单。若要在该目录写入草案，可给 Python 命令追加 `--apply`。

```sh
demo="$(mktemp -d)"
python3 -B project-manager/scripts/project.py new "$demo" --name 示例库存 --objective "刷新后仍能查到入库记录"
```

**2. 接手一个测试通过但仍有问题的项目。** 先看五项盘点，再运行原测试和重载对照。

```sh
python3 -B project-manager/scripts/project.py adopt examples/inventory --name 示例库存 --format markdown
node examples/inventory/tests/stock.test.mjs
node examples/reload.mjs
```

第一条测试通过。重载对照输出如下。

```text
Before module reload [ 'A' ]
After module reload  []
Reproduced INV-1. The record only lived in the first module instance.
```

这里证明了模块重新加载后记录丢失，真实浏览器刷新仍要另验。可对照[需求](examples/inventory/docs/PRD.md)、[实现](examples/inventory/src/stock.mjs)和[评审示范](project-manager/references/example.md)。

**3. 检查一份模拟的关闭记录。**

```sh
python3 -B project-manager/scripts/defect.py examples/verified.json --require-complete
```

从副本中移除 `feedback.ack` 再运行，记录会停在“已核准关闭，待回传”，退出码为 1。校验器检查流程一致性，证据真实性仍需从原始记录核实。

## V5 的可靠性与隐私

- **并发防重。** 使用同一本地注册表的调用按项目与角色登记申请。创建结果不明确时先核对已有回执。多根目录存在歧义时不自动创建。
- **增量检查。** 已有有效检查点且 Git 分支干净时，优先核对新增提交和未结事项。历史失效、分支改变或出现未提交工作时重新盘点。[管理自检](project-manager/references/health.md)
- **证据边界。** 文件名盘点最多扫描 10000 项、7 层。发现测试脚本不能证明测试已通过，发现部署文件也不能证明已上线。默认不访问生产环境。
- **本机数据。** 明文元数据位于 `$CODEX_HOME/project-manager/`，默认 `~/.codex/project-manager/`。不要公开私有路径、会话 ID 或回执。只读检查不会创建注册表。索引不授予权限。未验证 Windows 原生自动创建或跨主机协调。

<details>
<summary>升级、卸载和运行测试</summary>

升级前先确认没有进行中的建会话操作。将旧版备份到技能扫描范围外，再安装完整的新版子目录。V4 记录可读，旧文本确认需核实原始回执并补齐结构化字段后才能判定闭环。

卸载时将技能目录移出安装位置。定时任务、现有会话和本机索引分别管理，卸载不会自动停止它们。

### 运行测试

建议在仓库根目录使用 Python 3.12、Node.js 22+ 和 Git。PyYAML 仅用于测试。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install PyYAML==6.0.3
sh tests/run.sh
```

测试套件包含 85 项 Python 测试和 41 项 Node.js 测试，使用临时工程与模拟会话接口，不创建真实 Codex 会话或触发真实派单。

</details>

[项目生命周期](project-manager/references/lifecycle.md) · [接管评审](project-manager/references/takeover.md) · [贡献指南](CONTRIBUTING.md) · [版本变更](CHANGELOG.md) · [MIT 许可证](LICENSE)
