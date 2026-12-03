---
kind: job
role: optimizer
task_id: weekly-optimizer
title: Weekly review of the setup
schedule: "Weekly, one fixed weekday morning (set it in the scheduler)"
status: paused
created: 2026-12-03
---
# Weekly review of the setup

The scheduler's task `weekly-optimizer` only points here; this file is the job's full definition. Maintainer-owned.

## Instructions

Work in this repo as the Optimizer: read `.agents/skills/xray-optimizer/SKILL.md` and follow its routine for the past seven days.

1. Read the week's notes, the to-do threads that changed (`git log --since="7 days ago" -- .agents/`), the lint reports, and `python3 .agents/tools/check.py`.
2. Per role, the charter checks; then structure; then interruptions (what reached the maintainer, by class); then the recorded routes and the AI-sizing note.
3. Write `coe/reviews/YYYY-MM-DD.md` with findings and a scorecard per role.
4. Propose each change as an action on the matching topic, or one new topic for the review. Change nothing outside `coe/reviews/` and `coe/tooling/`.
5. On the first run of a month, exercise every tool in `coe/tooling/` and update its `status` and `verified` date.
6. Don't commit (the Linter's daily job does), no gated actions, no writes to any external system. Final reply: the review's path and its top three findings.
