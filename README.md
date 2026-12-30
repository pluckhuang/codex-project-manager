# Project Manager for Codex

[English](README.en.md) · [安装](#安装) · [使用指南](docs/guide.md) · [MIT](LICENSE)

**一个让 Codex 自动协调产品、研发和独立测试的 Skill。** 你定目标、做决策，产品总控跟进开发和验收。新项目和已有工程都能用。

## 为什么用它？

- **少传话**　在一个会话里提需求、看进度、收结果。
- **紧扣目标**　对照原目标和验收标准，及时发现遗漏。
- **独立验收**　由单独的测试会话验证实际功能，失败后跟进修复和复验。
- **换会话也能继续**　从项目记录恢复进度和关键决策。

## 如何协作？

```mermaid
flowchart TD
    U["你"] <-->|目标与进展| P["产品总控"]
    P <-->|开发与修复| D["研发总控"]
    P <-->|验证与反馈| Q["独立测试"]

    style P fill:#dbeafe,stroke:#3b82f6,color:#1e3a8a
    style D fill:#ecfdf5,stroke:#10b981,color:#065f46
    style Q fill:#fff7ed,stroke:#f97316,color:#9a3412
```

跨会话协作需要客户端支持和你的授权。定时检查需单独开启。

## 安装

在 Codex 中发送以下指令。

```text
$skill-installer 请从 https://github.com/pluckhuang/codex-project-manager/tree/main/project-manager 安装 project-manager
```

## 快速开始

打开项目目录，在 Codex 中输入一行。

```text
$project-manager
```

默认只读。Codex 会列出进度、下一步和待决事项。如果目录为空，会先问你想做什么。

| 场景 | 可直接发送的消息 |
|---|---|
| 新建项目 | `$project-manager 新建库存系统，登记入库后刷新页面仍能查到记录。` |
| 接手项目 | `$project-manager 接管当前项目，先评审，不改代码。` |
| 建立团队 | `$project-manager 建立产品总控、研发总控和独立测试，复用已有会话。` |

## 日常使用

直接对产品总控说就行。

> 检查当前进度，有没有偏离原目标？
>
> 继续上次批准的任务，避免重复安排。
>
> 验收入库功能。检查刷新后记录是否还在、重复提交是否只记一次。发现问题就安排修复，复验后告诉我。

[两分钟试用](docs/guide.md#demo) · [验收示例](project-manager/references/example.md) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)
