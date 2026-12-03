# Scheduled jobs

Each scheduled job's whole definition (role, schedule, instructions) is one file here, `<task-id>.md` ([format](../../docs/schemas.md#job)). The scheduler's task with the same ID (a desktop scheduled task, cron, or a CI schedule) only says "follow `.agents/jobs/<task-id>.md` in this repo", plus the hard guardrails: no gated actions, and only the Linter's daily job commits.

**Maintainer-owned.** Roles never edit these files; they propose changes as `change` actions on a topic. The Linter's daily commit refuses changes to this folder.

| Job | Role | Status |
|---|---|---|
| [daily-lint](daily-lint.md) | Linter | paused until you schedule it |
| [weekly-optimizer](weekly-optimizer.md) | Optimizer | paused until you schedule it |

To start one: create the scheduler's task with the same ID, then set the file's `status: active`. A job runs only while its scheduler runs (a desktop app's tasks run while the app is open).
