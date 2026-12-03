# Quality

Owned by the Quality Engineer ([charter](../.agents/skills/xray-quality-engineer/SKILL.md)).

- `rubric.md`: the principles code is reviewed against, each with an ID, so findings can name them.
- `reviews/<subject>/YYYY-MM-DD.md`: one page per review ([format](../docs/schemas.md#review)); the newest per subject is the current one.
- `test-plans/` and `personas/`: regression and user tests on the real UI.
- `evaluation/`: eval designs (what is measured, the dataset's location and version, the grader) and their runs. Datasets stay in the product or eval repos.

A score is given only where evidence exists at that level; everything else is `unverified`.
