# Project Manager for Codex

[English](README.en.md) · [安装](#安装) · [使用指南](docs/guide.md) · [MIT](LICENSE)

**让 Codex 像一支软件团队一样协作。**

这是一个支持多角色协作的 Codex Skill。你只需和产品总控沟通，就能从零启动项目，或接手已有工程。

## 为什么用它？

- **少传话**　在一个会话里提需求、看进度、收结果。
- **防止跑偏**　对照原目标和验收标准，及时发现遗漏。
- **独立验收**　单独的测试会话验证功能，修复后再复验。
- **换会话也能继续**　从项目记录恢复进度和关键决策。

## 如何协作？

产品总控协调研发总控和独立测试。虚线表示可按需加入的[专业角色](project-manager/references/specialists.md)。

```mermaid
flowchart TD
    U["你"] <--> P["产品总控"]
    P <--> D["研发总控"]
    P <--> Q["独立测试"]
    P -.-> UX["产品设计<br/>UI/UX 设计"]
    D -.-> DEV["前端研发<br/>后端研发"]
    D -.-> OPS["AI 与算法研发<br/>交付与运维"]

    style P fill:#dbeafe,stroke:#3b82f6,color:#1e3a8a
    style D fill:#ecfdf5,stroke:#10b981,color:#065f46
    style Q fill:#fff7ed,stroke:#f97316,color:#9a3412
    classDef optional fill:#f8fafc,stroke:#64748b,stroke-dasharray:4 3,color:#334155
    class UX,DEV,OPS optional
```

跨会话协作需客户端支持和你的授权。V5.2 支持研发、测试和设计分别获授权后主动回传结果。总控收到后先核对证据，再按授权接续。暂停期间不会自动恢复研发。定时检查按项目单独开启，仅用于补查遗漏。

## 安装

在 Codex 中发送以下消息。

```text
$skill-installer https://github.com/pluckhuang/codex-project-manager/tree/main/project-manager
```

## 快速开始

打开项目目录，向 Codex 发送这条消息。

```text
$project-manager
```

默认只读，列出进度、下一步和待决事项。如果目录为空，Codex 会先问你想做什么。

| 场景 | 输入示例 |
|---|---|
| 新建项目 | `$project-manager 新建一个库存管理系统` |
| 接手项目 | `$project-manager 接管当前项目，先评审，不改代码` |
| 建立团队 | `$project-manager 建立项目协作团队，复用已有会话` |
| 增加角色 | `$project-manager 增加 UI/UX 设计和前端研发角色` |

之后直接对产品总控说就行。

> 让 UI/UX 设计检查手机上的入库流程，安排前端修复。独立测试确认刷新后记录仍在、重复提交只记一次，再告诉我结果。

[两分钟试用](docs/guide.md#demo) · [验收示例](project-manager/references/example.md) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)
