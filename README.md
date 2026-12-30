# Project Manager for Codex

**用一句话接手一个写到一半的项目。** 让 Codex 查清上次做到了哪里、哪些功能有证据、下一步该由谁接手。

[English](README.en.md) · [V5 更新](CHANGELOG.md) · [MIT](LICENSE) · [安装](#安装) · [两分钟试用](#两分钟试用) · [三会话协作](#三会话协作) · [运行测试](#运行测试)

```text
$project-manager 接管
```

假设你接到一个库存应用。需求写着“刷新后还能查到刚登记的货物”，页面显示“保存成功”，开发者提交的测试也全绿。该让客户试用了吗？

一次有用的接管评审，应该能给出这样的答复。

> **暂缓验收。** 现有测试只在同一个模块中写入和读取，重新加载后记录消失。
>
> **下一步**　保留失败样本，补做保存、刷新回查和重复提交验证。
>
> **需要你决定**　数据只需在这台电脑保留，还是要在多台设备间共享？

这个例子可以[在本机复现](#两分钟试用)。你也可以在自己的项目里先用 `$project-manager 检查`，只读了解现状。

## 日常怎么用

| 你在 Codex 里说 | Skill 会做什么 |
|---|---|
| `$project-manager` | 识别当前目录、项目资料和已有分工，给出下一步 |
| `$project-manager 新建一个库存项目` | 明确首个用户任务，在独立目录准备项目草案 |
| `$project-manager 接管` | 核对产品、设计、研发、测试、交付，列出已完成和待核实的部分 |
| `$project-manager 自检` | 只读检查角色、目录、授权、调度、未结回执及证据缺口。无法核实的事项单列 |
| `$project-manager 检查` | 只读查进度和风险，不建会话、不派发任务 |
| `$project-manager 继续开发` | 找到最后一项已批准的工作。研发仍在执行时避免重复派发 |
| `$project-manager 复验 INV-7` | 对照原失败场景、修复版本和关联回归，给出通过、退回或待补证结论 |

**三个使用特点**

- **已有工程直接接手。** 只有设计稿、没有需求文档、已有前端或已经上线，都能找到对应的评审入口。保留原目录、未提交改动和既有决策。
- **一个会话管理工作。** 你在产品总控提出需求、确认范围、查看验收。研发总控与独立测试各自保留过程和证据。小项目也可以只用两个角色。
- **换会话也能接上。** 以提交、验收记录和回执为准。已发出但未确认的任务先查送达情况，避免重复派发。缺陷复发沿用原编号，保留以前的失败证据。

## V5 如何避免重复劳动

| 容易遇到的情况 | 处理方式 |
|---|---|
| 两个会话同时接管同一项目 | 同机同一索引只允许一个调用先取得该角色的创建资格 |
| 创建后网络中断 | 先核对申请、实际会话与回执，避免盲目重建 |
| 项目有多个根目录 | 自动创建前停止，等明确唯一目标 |
| 测试通过，但用户流程仍不符合要求 | 产品总控写明拒绝原因，原编号退回。也可以暂缓补证 |
| 用户问“上次之后改了什么” | 使用已核实的本地检查点，优先核对新增提交和未结任务。状态不可靠时重新盘点 |

关于本机索引、权限与恢复，请看[管理自检](project-manager/references/health.md)。插件或客户端支持的功能可能不同。自动建会话不代表已开启后台监督。

## 安装

在支持 Skill 的 Codex 环境中发送下面这条请求。安装目录是仓库中的 [project-manager/](project-manager/SKILL.md)。

```text
$skill-installer 请从 https://github.com/pluckhuang/codex-project-manager/tree/main/project-manager 安装 project-manager
```

也可手动安装。以下是 macOS 或 Linux 上的用户级安装示例。已有同名 Skill 时命令会停止，保留旧版。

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

打开目标项目，输入 `$project-manager`。若未识别，请在保存好当前工作后重新打开客户端。查看 [Codex Skills 说明](https://learn.chatgpt.com/docs/build-skills)。

本地脚本使用 Python 3.10+ 标准库和 Git。建议用 Python 3.12。自动发现、建立和协调会话依赖当前 Codex 客户端提供的项目及会话工具。没有这些工具时，仍可进行本地盘点、整理验收依据和生成角色启动词。

## 两分钟试用

在克隆后的仓库根目录运行，使用 Python 3 和 Node.js。无需模型、真实项目或线上账号。

```sh
node examples/inventory/tests/stock.test.mjs
node examples/reload.mjs
```

第一条测试通过。第二条在全新的模块实例中读回同一条记录，得到以下结果。

```text
Before module reload [ 'A' ]
After module reload  []
Reproduced INV-1. The record only lived in the first module instance.
```

第二条命令成功表示复现了问题。这里只验证模块重载，浏览器端仍要另验。对照 [需求](examples/inventory/docs/PRD.md)、[实现](examples/inventory/src/stock.mjs) 和 [接管评审示范](project-manager/references/example.md)，可以看到开发自测和用户验收的差别。

再试一次缺陷记录校验，使用另一份合成的流程样本。

```sh
python3 -B project-manager/scripts/defect.py examples/verified.json --require-complete
```

试着从样本副本里去掉 `feedback.ack` 再运行。结果会停在“已核准关闭，待回传”，退出码为 1。校验器只检查记录的一致性，无法证明测试真的执行过，实际验收仍要回读原始证据。

## 三会话协作

```mermaid
flowchart LR
    U[你] -->|提出需求 · 确认范围| P[产品总控]
    P -->|派发任务| D[研发总控]
    D -->|修复提交与自测| P
    P -->|指定版本与场景| Q[独立测试]
    Q -->|复验结果与证据| P
    P -->|退回修复或回传结论| D
    P -->|重要成果 · 待决事项| U
```

第一次可以直接使用下面的指令。

```text
$project-manager 接管当前项目，复用已有会话，补建产品总控、研发总控和独立测试。先评审，不改代码。
```

- **产品总控** 核实用户目标，协调优先级，对指定版本核准关闭，并确认结果已回传和记录。
- **研发总控** 负责实现、自测、提交及同步工程记录。默认保留唯一写入者。
- **独立测试** 复现旧问题，在隔离环境核对指定修复版本。失败按原编号退回，缺证据保持待验。

只说“接管”时先盘点，需要新建会话才确认。会话创建、跨会话发送、定时监督和上线分别核实权限。角色名称相似、项目目录有歧义或活动会话仍在写入时，先核对再执行。

## 能力与边界

| 场景 | 详细说明 |
|---|---|
| 半途项目或遗留工程 | [五项接管评审](project-manager/references/takeover.md) |
| 需求、实现和产品验收 | [角色分工](project-manager/references/operations.md) |
| 设计、前端、后端、AI、测试、运维 | [按需增加专业角色](project-manager/references/specialists.md) |
| 退回、重开、回传中断 | [缺陷处理流程](project-manager/references/defects.md) · [只读校验器](project-manager/references/defect-check.md) |
| 更换会话、定期监督 | [授权与恢复](project-manager/references/continuity.md) |
| 上线维护、回退和退役 | [生命周期](project-manager/references/lifecycle.md) |

文件盘点基于路径和命名规则，可能漏掉自定义脚本。存在测试文件不能证明用例通过，存在部署清单也不能证明版本已上线。仅在环境与授权允许时执行真实验证。默认不访问生产系统。

## 兼容性、隐私和恢复

- 使用 Codex 本机桌面会话工具及支持 POSIX 文件锁的 macOS 或 Linux 环境，才能启用跨进程自动建会话。没有专用工具时仅做本地盘点和提供启动建议。Windows 原生自动创建、远程多机协调未验证。
- 项目发现覆盖常用文件名和脚本，最多扫描 10000 项、7 层目录。它不会执行待接管项目的构建或测试脚本。AI 评审另按实际权限读取必要证据。请先确认可提供的材料。
- 角色绑定和可选检查点存放在 `$CODEX_HOME/project-manager/`，默认 `~/.codex/project-manager/`，与技能安装目录分离。这里是明文本机元数据，路径、私有 ID 和回执不要提交。只读检查不建立注册表。索引不能授予权限。没有收集到调度记录时会标明未核实。
- **升级**　在没有进行中的建会话操作时，将原技能目录备份到技能扫描范围外，核实新版本后安装完整的 `project-manager/` 子目录。V4 记录可读，旧文本确认需核对原始回执并补齐结构化字段后才能判定闭环。
- **卸载**　将技能目录移出安装位置。若有定时任务，另行核实并按需停用。保留或单独备份本地索引，避免遗失待核对的创建请求。卸载不改工程或真实会话。

## 运行测试

从仓库根目录运行。建议使用 Python 3.12、Node.js 22 或更高版本及 Git。PyYAML 只用于仓库测试。测试使用临时工程和模拟会话接口，不会创建真实 Codex 会话或触发实际派单。

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install PyYAML
sh tests/run.sh
```

当前覆盖 85 项 Python 测试、41 项 Node.js 测试，以及示例工程与缺陷记录演练。脚本测试不能替代真实客户端的权限核验或真实项目验收。

[贡献与复验](CONTRIBUTING.md) · [更新记录](CHANGELOG.md) · [MIT 许可证](LICENSE)
