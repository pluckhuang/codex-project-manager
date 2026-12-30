# Project Manager for Codex

[简体中文](README.md) · [User guide](docs/guide.md#english) · [MIT](LICENSE)

**Manage your project from one Codex chat.** You set the goals and make decisions. With your approval, the product lead coordinates engineering and independent QA, then reports back.

## Install

Send this message in Codex.

```text
$skill-installer Install project-manager from https://github.com/pluckhuang/codex-project-manager/tree/main/project-manager
```

## Quick start

Open your project directory and choose a prompt. For a read-only review of progress, risks and next steps, just type `$project-manager`.

| Goal | Message to Codex |
|---|---|
| Start in an empty directory | `$project-manager Start an inventory app. After I record a delivery, I should still see it when I refresh the page.` |
| Take over a project | `$project-manager Take over this project. Review it without changing code.` |
| Set up a team | `$project-manager Reuse existing chats. Create any missing product lead, engineering lead and independent QA chats.` |

## Everyday use

Talk to the product lead in plain language.

- “Where are we? Are we still working toward the original goal?”
- “Resume the last approved task. Skip work already in progress.”
- “Check that deliveries survive a page refresh and that submitting twice records only one delivery.”

The product lead checks requirements and assigns work. Engineering builds and tests the change. Independent QA checks it against the original requirements. The product lead follows up on failures and flags anything still unverified.

Cross-chat coordination requires compatible tools and your permission. Scheduled checks are opt-in.

[Two-minute demo](docs/guide.md#demo) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)
