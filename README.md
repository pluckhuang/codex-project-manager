# Project Manager for Codex

[English](README.en.md) · [使用指南](docs/guide.md) · [MIT](LICENSE)

**让 Codex 管理你的项目。** 你只需在产品总控会话中说清目标、做出决策。授权后，产品总控协调研发和独立测试，向你汇报结果。

## 安装

在 Codex 中发送以下指令。

```text
$skill-installer 请从 https://github.com/pluckhuang/codex-project-manager/tree/main/project-manager 安装 project-manager
```

## 快速开始

打开项目目录，按需发送一条消息。只输入 `$project-manager` 可只读查看进度、风险和下一步。

| 你想做什么 | 在 Codex 中输入 |
|---|---|
| 从空目录立项 | `$project-manager 新建库存系统，登记入库后，刷新页面仍能查到记录。` |
| 接手已有项目 | `$project-manager 接管，先评审，不改代码。` |
| 建立协作团队 | `$project-manager 复用已有会话，补建缺少的产品总控、研发总控和独立测试会话。` |

## 日常使用

在产品总控会话里直接说就行。

- “现在做到哪了？有没有偏离原目标？”
- “继续上次批准的任务，已在做的不要重复安排。”
- “验收入库功能。刷新后还要能查到记录，重复提交只能记一次。”

产品总控核对需求、安排任务。研发总控实现并自测，独立测试按原需求复验。发现问题后，产品总控跟进修复并汇报尚未验证的部分。

跨会话协作需要客户端支持和你的授权。定时检查需单独开启。

[两分钟试用](docs/guide.md#demo) · [验收示例](project-manager/references/example.md) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)
