# COE

Two roles keep the setup itself healthy: the [Optimizer](../.agents/skills/xray-optimizer/SKILL.md) reviews it every week and proposes improvements; the [Linter](../.agents/skills/xray-linter/SKILL.md) validates it every day and fixes what is mechanical.

- [reviews/](reviews/README.md): one page per Optimizer review.
- [lint/](lint/README.md): one page per Linter run.
- [tooling/](tooling/README.md): one page per tool, and which tool to use for which task.

## Rules and what enforces them

When agents break the same rule twice, the "correct" method turns it into something that enforces it: a structure, a check whose message names the fix, or a test, before any more text. Each such rule gets a row here, so the enforcement can be found and is not removed by accident.

| Rule | Enforced by |
|---|---|
| A to-do's action lines, record lines and derived states follow the format | `check.py`: errors |
| A gated action (`message`, `meeting`, `publish`, `install`, `release`) is never done without an earlier approval line | `check.py`: error |
| A development topic is sized in AI hours before its first change, and its actual is recorded at close | `check.py`: errors |
| An ID is defined once and every reference resolves | `check.py`: errors |
| No contact details and no absolute local paths in tracked files | `check.py`: errors |
| Every role is listed in AGENTS.md; every other skill is routed from it | `check.py`: error and warning |
