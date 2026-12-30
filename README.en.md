# Project Manager for Codex

[简体中文](README.md) · [Install](#install) · [User guide](docs/guide.md#english) · [MIT](LICENSE)

**A Codex skill that coordinates product, engineering and independent QA.** You set the goals and make decisions. The product lead tracks delivery and verifies results on new or existing projects.

## Why use it?

- **Less back-and-forth** — Request changes, check progress and get results in one chat.
- **Stay on track** — Compare work with the original goals and acceptance criteria.
- **Independent checks** — A separate QA chat tests the feature and retests fixes.
- **Pick up where you left off** — Project records preserve progress and decisions across chats.

## How it works

```mermaid
flowchart TD
    U["You"] <-->|Goals and updates| P["Product lead"]
    P <-->|Builds and fixes| D["Engineering lead"]
    P <-->|Tests and feedback| Q["Independent QA"]

    style P fill:#dbeafe,stroke:#3b82f6,color:#1e3a8a
    style D fill:#ecfdf5,stroke:#10b981,color:#065f46
    style Q fill:#fff7ed,stroke:#f97316,color:#9a3412
```

Cross-chat coordination requires compatible tools and your permission. Scheduled checks are opt-in.

## Install

Send this message in Codex.

```text
$skill-installer Install project-manager from https://github.com/pluckhuang/codex-project-manager/tree/main/project-manager
```

## Quick start

Open your project directory and type this in Codex.

```text
$project-manager
```

Get a read-only summary of progress, next steps and open decisions. In an empty directory, Codex asks what you want to build.

| Goal | Example prompt |
|---|---|
| Start a project | `$project-manager Start an inventory app. Keep deliveries visible after a page refresh.` |
| Take over a project | `$project-manager Take over this project. Review it without changing code.` |
| Set up a team | `$project-manager Reuse existing chats and create any missing product lead, engineering lead and independent QA chats.` |

## Everyday use

Just ask the product lead.

> Are we still on track with the original goals?
>
> Resume the last approved task. Skip work already in progress.
>
> Check that deliveries survive a refresh and that submitting twice records only one delivery. Arrange fixes and report back after QA retests.

[Two-minute demo](docs/guide.md#demo) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)
