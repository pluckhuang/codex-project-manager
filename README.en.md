# Project Manager for Codex

[简体中文](README.md) · [MIT](LICENSE) · [Install](#install) · [Try the example](#try-the-example)

Pick up an unfamiliar software project with one short prompt. Project Manager helps Codex identify what shipped, what still needs evidence and which decision needs your attention. The skill includes Chinese instructions and accepts natural language. Ask for the report in English if you prefer.

```text
$project-manager Take over this project. Review it first without changing code.
```

## How it works

| Ask Codex | What to expect |
|---|---|
| `$project-manager` | Read-only orientation using the current project, Git status, documents and available chat history |
| `$project-manager Check progress` | A short assessment of actual results, risks and next steps |
| `$project-manager Resume development` | Identify the last approved task and check for work already in progress |
| `$project-manager Retest INV-7` | Check the original failure, the exact build, related regressions and the closeout record |

When a project needs independent review, ask Codex to set up the team once.

```text
$project-manager Reuse existing chats. Create the missing product lead,
engineering lead and independent QA chats. Start with a read-only assessment.
```

The **product lead** coordinates the work and signs off on a specific build. The **engineering lead** owns implementation, tests and project records. **Independent QA** checks the original failure and related behavior in isolation. Failed checks return to engineering under the same ID. Sign-off, acknowledgment and updating the project record are tracked separately.

The skill checks existing roles before creating new ones. Creation, messaging and recurring checks depend on available Codex tools and explicit permissions. A role description does not grant permission. You can also use the local scripts without these integrations.

## Install

Ask Codex to install the [project-manager directory](project-manager/SKILL.md).

```text
$skill-installer Install https://github.com/pluckhuang/codex-project-manager/tree/main/project-manager
```

For manual installation, see [the shell commands](README.md#安装). Only the project-manager directory is needed. The local inventory tools use Python 3 and Git. See the [official skills guide](https://learn.chatgpt.com/docs/build-skills).

## Try the example

An inventory app says “Saved” and its test passes. The requirement says the record must survive a refresh. Does the test cover that?

```sh
node examples/inventory/tests/stock.test.mjs
node examples/reload.mjs
```

The first test reads from the same in-memory array that it just wrote to. The second command demonstrates that a fresh module instance loses the record. It succeeds when it reproduces the issue. A separate browser test is needed to confirm the user experience.

Run the standalone record checker against synthetic evidence.

```sh
python3 -B project-manager/scripts/defect.py examples/verified.json --require-complete
```

Remove `feedback.ack` from a copy and try again. The incomplete record returns exit code 1. The checker verifies consistency, leaving the authenticity of the evidence to the reviewer.

## V5 reliability and privacy

Ask for `$project-manager 自检` (health check) to review role bindings, authorization, unresolved receipts and scheduled work. Missing evidence is reported as unknown. A clean Git branch with a verified checkpoint can use incremental checks. A branch change, uncommitted work or missing history triggers a full inventory.

Automatic chat creation needs supported local Codex desktop tools and POSIX file locks. The single-root guard stops ambiguous projects before creation. Requests sharing one local registry are serialized per role. A timeout leaves a pending claim to reconcile before trying again. This is not a distributed lock.

The optional registry stores plain metadata under `$CODEX_HOME/project-manager/`, separate from the skill folder. Keep it private. No permissions derive from cached IDs. Read-only checks do not register projects. The checker reads old records but requires matching structured acknowledgments to report completion.

To upgrade, back up the old skill outside the discovery path and install the complete new skill folder. To uninstall, move the skill folder out of the discovery path. Scheduled tasks, role bindings and existing chats are separate and need individual review.

## Tests

Use a virtual environment with Python 3.12, PyYAML, Node.js 22+ and Git. Run `sh tests/run.sh` from the repository root. The 126 tests use temporary projects and simulated chat APIs. They do not send messages, start agents or access a production deployment.
