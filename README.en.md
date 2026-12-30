# Project Manager for Codex

[![GitHub Actions](https://github.com/pluckhuang/codex-project-manager/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/pluckhuang/codex-project-manager/actions/workflows/test.yml) · [简体中文](README.md) · [Install](#install) · [Try both paths](#try-both-paths) · [MIT](LICENSE)

**Start from an idea or take over an existing project in one prompt.** Work through one product lead chat. With the right permissions, it coordinates engineering and independent QA, then brings the results back to you.

Open your project in Codex and start here.

```text
$project-manager
```

This first look is read-only. Expect a short answer about what exists, what should happen next and which decisions need you. The skill instructions are in Chinese. You can ask Codex to respond in English.

## Two ways to start

### Build from scratch

Open a dedicated empty directory and describe the first user task.

```text
$project-manager Start an inventory app. A warehouse clerk should be able to record a delivery and find it after refreshing the page.
```

The skill helps define the first acceptance check and prepares four drafts covering the project brief, requirements and acceptance, engineering progress, and session recovery. It preserves conflicting files. An important early decision is whether the record must persist on one device or sync across several.

### Take over existing work

```text
$project-manager Take over this project. Review it before changing code.
```

Codex reviews requirements, designs, implementation, test evidence and delivery records. It separates confirmed behavior from assumptions and preserves work in progress.

For example, the inventory app shows “Saved” and the existing test passes. Reloading the module reveals that every record disappears. The useful next step is to preserve that failure, then check persistence and duplicate submissions. [Reproduce the example](#try-both-paths).

## Three chats, one point of contact

```text
$project-manager Reuse existing chats. Create any missing product lead, engineering lead and independent QA chats. Start with a read-only assessment.
```

```mermaid
flowchart LR
    U[You] -->|Goals and decisions| P[Product lead]
    P -->|Approved work| D[Engineering lead]
    D -->|Commit and test results| P
    P -->|Build and original scenario| Q[Independent QA]
    Q -->|Evidence and limits| P
    P -->|Return for fixes or confirm closure| D
    P -->|Results and decisions| U
```

- **Product lead** clarifies scope, assigns approved work, checks evidence and signs off on a specific build.
- **Engineering lead** implements the change, runs tests, returns a commit and updates project records.
- **Independent QA** reproduces the original failure in isolation and checks related behavior on the specified build.

Once authorized, the product lead can coordinate these steps without asking you to relay each message. A failed check goes back to engineering under the same issue ID. The lead can reject a technically passing build if an approved user requirement remains unmet. Closure requires acknowledgment and a verified record update. A missing receipt calls for reconciliation before another dispatch.

Chat creation, messaging and scheduling require compatible tools and user authorization. Creating chats does not start recurring checks. A two-role setup is also available.

## Install

Ask Codex to install the [skill directory](project-manager/SKILL.md).

```text
$skill-installer Install https://github.com/pluckhuang/codex-project-manager/tree/main/project-manager
```

See the [manual install commands](README.md#安装) or the [official skills guide](https://learn.chatgpt.com/docs/build-skills). The local scripts use Python 3.10+ and Git. Automatic creation needs the local Codex desktop project and chat tools, a single project root and POSIX file locks. Without those integrations you can still run inventory and check records.

## Everyday prompts

**Once the team is set up, stay in the product lead chat.** Use plain language there. The optional prompts below are useful for invoking the skill explicitly in another chat. They are not terminal commands.

| When | Example prompt |
|---|---|
| You need progress and risks | `$project-manager Check progress` |
| A chat binding or scheduled review may be broken | `$project-manager Run a health check` |
| Approved work was paused | `$project-manager Resume development without duplicating active work` |
| A feature is ready for its first acceptance review | `$project-manager Verify the inventory feature against the approved requirements` |
| A known issue has a new fix | `$project-manager Retest INV-7 on build B3` |
| A closed issue recurs | `$project-manager Reopen INV-7 on build B4 and preserve the earlier results` |

Progress and health checks are read-only. Return an open issue that failed a retest for another fix under the same ID. Reopen only after a previous closure.

## Try both paths

From the repository root, use Python 3, Git and Node.js. These examples need no account or AI model.

**Start a project.** Preview the four documents in an empty temporary directory. Add `--apply` to create them.

```sh
demo="$(mktemp -d)"
python3 -B project-manager/scripts/project.py new "$demo" --name Inventory --objective "Find a delivery after a refresh"
```

**Review an existing one.** Inventory the fixture, run the passing test, then reproduce the missing record in a fresh module instance.

```sh
python3 -B project-manager/scripts/project.py adopt examples/inventory --name Inventory --format markdown
node examples/inventory/tests/stock.test.mjs
node examples/reload.mjs
```

The second Node command succeeds when it reproduces the issue. Actual browser behavior needs a separate check.

**Check the handoff.** Use the synthetic evidence in the repository.

```sh
python3 -B project-manager/scripts/defect.py examples/verified.json --require-complete
```

Remove `feedback.ack` from a copy and try again. The incomplete record returns exit code 1. The checker verifies consistency. Reviewers still need to verify the original evidence.

## Reliability and privacy

Concurrent requests sharing the same local registry reserve a role before creation. After a timeout, verify any pending request before retrying. A clean branch with a verified checkpoint can use incremental checks. A branch change, uncommitted work or missing history triggers a full inventory.

The local registry stores plain metadata under `$CODEX_HOME/project-manager/`, separate from the skill folder. Keep it private. No permissions derive from cached IDs. Read-only checks do not register projects. Windows-native creation and cross-host coordination are unverified.

To upgrade, back up the old skill outside the discovery path and install the new skill folder. To uninstall, move the folder out of the discovery path. Review scheduled tasks, local metadata and existing chats separately.

## Tests

Use Python 3.12, PyYAML 6.0.3, Node.js 22+ and Git. Run `sh tests/run.sh` from the repository root. The 126 tests use temporary projects and simulated chat APIs. They do not send messages, start agents or access a production deployment.

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
