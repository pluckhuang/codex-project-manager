# 使用指南 · User guide

[中文首页](../README.md) · [English](#english) · [两分钟试用 / Demo](#demo)

## 安装与维护

本地脚本需要 Python 3.10+ 和 Git。优先使用[首页安装指令](../README.md#安装)。手动安装见下方[命令](#manual-install)。安装后在目标项目中输入 `$project-manager`。若未识别，保存工作后重启客户端。

- **升级**　等会话创建结束，将旧版移到技能目录之外备份，再安装完整的新版。V4 记录仍可读，旧文本确认需核实原始回执并补齐结构化字段。
- **卸载**　将技能移出安装目录。已有会话、定时任务和本机索引需分别管理。

## 什么时候用哪条指令

在产品总控里直接说需求即可。换到新对话时，可用 `$project-manager` 加下列提示。

| 目的 | 提示 |
|---|---|
| 只读查看进度和风险 | 检查 |
| 只读核对会话绑定、授权与调度 | 自检 |
| 恢复已批准的任务 | 继续开发 |
| 首次核对交付 | 验收入库功能 |
| 验证已知问题的修复 | 复验 INV-7 的 B3 版本 |
| 已关闭的问题复发 | INV-7 在 B4 复发，按原编号重开 |

复验失败时沿原编号退回修复。测试通过后，产品总控还要核对用户需求，确认研发收到结论并同步记录。环境不足时保留待验。详见[缺陷流程](../project-manager/references/defects.md)和[记录校验](../project-manager/references/defect-check.md)。

## 权限与隐私

自动创建会话依赖本机 Codex 项目和会话工具、单一项目根目录与 POSIX 文件锁。缺少这些条件时仍能盘点项目、检查记录。跨会话发送和定时检查需分别授权。定时检查要说明频率与停止条件。

本机明文元数据存放在 `$CODEX_HOME/project-manager/`，默认路径为 `~/.codex/project-manager/`。只读检查不创建注册表。请勿公开私有路径、会话 ID 或回执。创建结果不明确时先核对回执，避免重复创建。Windows 原生创建和跨主机协调尚未验证。

[接管评审](../project-manager/references/takeover.md) · [角色分工](../project-manager/references/specialists.md) · [增量检查](../project-manager/references/health.md) · [授权与恢复](../project-manager/references/continuity.md)

## English

Local scripts require Python 3.10+ and Git. Use the [install prompt](../README.en.md#install) or the manual steps below. Open your project and type `$project-manager`. If Codex does not recognize the skill, save your work and restart the client. The skill instructions are in Chinese. You can ask for replies in English.

- **Review progress** or **run a health check** for a read-only check of the project or its chat bindings and schedules.
- **Resume development** to continue approved work. **Verify a feature** for its first review. **Retest INV-7 on B3** after a fix. **Reopen INV-7 on B4** if a closed issue returns.
- **Upgrade** after pending chat creation finishes. Back up the old skill outside the discovery path, then install the new folder. **Uninstall** by moving the skill out of that path. Manage chats, schedules and local data separately.

Automatic chat creation needs local Codex project and chat tools, a single project root and POSIX file locks. You can still review files and records without those integrations. Authorize messages and schedules separately. Specify the frequency and stop condition for scheduled checks.

Keep plain-text metadata in `$CODEX_HOME/project-manager/` private. The default is `~/.codex/project-manager/`. Read-only checks do not create a registry. Verify pending requests before retrying. Native Windows chat creation and cross-host coordination remain unverified.

## Manual install

macOS / Linux。目标目录已存在时停止，保留旧版。These commands stop if the destination already exists.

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

## Demo

在仓库根目录运行，另需 Node.js。使用虚构数据，无需模型。Run from the repository root with Node.js installed. The examples use synthetic data and need no model.

**预览立项文档 / Preview project drafts**

```sh
demo="$(mktemp -d)"
python3 -B project-manager/scripts/project.py new "$demo" --name Inventory --objective "Find a delivery after a refresh"
```

**复现记录丢失 / Reproduce a missing delivery**

```sh
python3 -B project-manager/scripts/project.py adopt examples/inventory --name Inventory --format markdown
node examples/inventory/tests/stock.test.mjs
node examples/reload.mjs
```

原测试通过，重载模块后记录丢失。浏览器刷新需另验。[查看评审示例](../project-manager/references/example.md)。The original test passes, but reloading the module loses the record. Browser refresh needs a separate test.

**检查关闭记录 / Check a closure record**

```sh
python3 -B project-manager/scripts/defect.py examples/verified.json --require-complete
```

从副本移除 `feedback.ack` 后再验，退出码为 1。校验器只检查记录一致性。Removing `feedback.ack` from a copy produces exit code 1. The checker validates consistency. Review the original evidence separately.
