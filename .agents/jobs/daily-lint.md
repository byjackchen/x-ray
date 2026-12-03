---
kind: job
role: linter
task_id: daily-lint
title: Daily lint and commit
schedule: "Daily, early morning (set the time in the scheduler)"
status: paused
created: 2026-12-03
---
# Daily lint and commit

The scheduler's task `daily-lint` only points here; this file is the job's full definition. Maintainer-owned.

## Instructions

Work in this repo as the Linter: read `.agents/skills/xray-linter/SKILL.md` and follow it.

1. Run `python3 .agents/tools/archive.py`. For each digest in `.agents/notes/digests/` with `summary: pending`, write its `## Summary` from that month's archived notes (what was decided and what changed, one bullet each with a link to its note; nothing that isn't in the notes), then set `summary: written`.
2. Run `python3 .agents/tools/check.py`.
3. Fix only mechanical problems (broken relative links, YAML header syntax, duplicate or malformed IDs). Never change the meaning of another role's page: add an action for that role to the matching topic instead (find it with `todo_find.py`; a new topic takes its ID from `next_id.py TODO`). Skip findings an open action already covers.
4. Re-run `check.py`, then write or update `coe/lint/YYYY-MM-DD.md`.
5. Commit only if `check.py` reports 0 errors. Stage everything not git-ignored and review `git diff --cached --stat`. If the staged diff touches `AGENTS.md`, `.agents/jobs/`, `.claude/` or `.mcp.json`, don't commit: unstage, and add an action (or a Reply, if one is open) to the "Daily commit held" topic: `- An · decide · maintainer · [Commit the held batch] Commit and push the held changes (<paths>; first held YYYY-MM-DD)`. Otherwise commit "Daily curation YYYY-MM-DD (scheduled)" with a short body naming the folders touched, and push. If the push fails, report it and leave the commit local.
6. No gated actions and no writes to any external system.
7. Final reply in three lines: errors and warnings before → after, fixes made, the commit pushed (or why not).
