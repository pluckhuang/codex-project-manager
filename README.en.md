# Project Manager for Codex

[简体中文](README.md) · [Install](#install) · [User guide](docs/guide.md#english) · [MIT](LICENSE)

**Make Codex work like a software team.**

This Codex skill coordinates design, engineering and independent QA. Start a new project or take over an existing one from a single chat with the product lead.

## Why use it?

- **Less back-and-forth** — Request changes, track progress and get results in one chat.
- **Stay on track** — Check work against the original goals and acceptance criteria.
- **Independent QA** — A separate chat tests features and retests fixes.
- **Pick up where you left off** — Project records preserve progress and decisions across chats.

## How it works

The product lead coordinates the engineering lead and independent QA. Dashed lines show optional roles. [Role guide in Chinese](project-manager/references/specialists.md)

```mermaid
flowchart TD
    U["You"] <--> P["Product lead"]
    P <--> D["Engineering lead"]
    P <--> Q["Independent QA"]
    P -.-> UX["Product design<br/>UI/UX design"]
    D -.-> DEV["Frontend<br/>Backend"]
    D -.-> OPS["AI and algorithms<br/>Delivery and operations"]

    style P fill:#dbeafe,stroke:#3b82f6,color:#1e3a8a
    style D fill:#ecfdf5,stroke:#10b981,color:#065f46
    style Q fill:#fff7ed,stroke:#f97316,color:#9a3412
    classDef optional fill:#f8fafc,stroke:#64748b,stroke-dasharray:4 3,color:#334155
    class UX,DEV,OPS optional
```

Cross-chat coordination requires compatible tools and your permission. In V5.2, each authorized role can report results and blockers directly to the product lead. On receipt, the lead checks evidence and pending work before taking the next approved step. Paused development stays paused. Scheduled checks are an opt-in fallback per project.

## Install

Send this message in Codex.

```text
$skill-installer https://github.com/pluckhuang/codex-project-manager/tree/main/project-manager
```

## Quick start

Open your project directory and send this in Codex.

```text
$project-manager
```

Get a read-only summary of progress, next steps and open decisions. In an empty directory, Codex asks what you want to build.

| Goal | Example prompt |
|---|---|
| Start a project | `$project-manager Start an inventory app` |
| Take over a project | `$project-manager Take over this project. Review it without changing code.` |
| Set up a team | `$project-manager Set up the project team. Reuse existing chats.` |
| Add specialists | `$project-manager Add UI/UX design and frontend engineering roles.` |

Then just ask the product lead.

> Have UI/UX review how we record deliveries on mobile. Ask frontend to fix any issues. Report back after QA checks that records survive a refresh and submitting twice creates only one entry.

[Two-minute demo](docs/guide.md#demo) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)
