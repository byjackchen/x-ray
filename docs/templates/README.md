# Templates

Copy a template to its destination, then replace every `<…>`. `check.py` skips this folder, so example IDs and links here don't count.

| Template | Copy to |
|---|---|
| [todo.md](todo.md) | `.agents/todos/<ID>-<slug>.md`, ID from `python3 .agents/tools/next_id.py TODO` |
| [note.md](note.md) | `.agents/notes/YYYY-MM-DD-HHMM-<role>-<slug>.md` |
| [job.md](job.md) | `.agents/jobs/<task-id>.md` |
| [project.md](project.md) | `portfolio/projects/PROJ-<slug>.md` |
| [tool.md](tool.md) | `coe/tooling/TOOL-<slug>.md` |
| [doc.md](doc.md) | `portfolio/docs/DOCS-<slug>.md` |
| [charter.md](charter.md) | `.agents/skills/xray-<role>/SKILL.md`, for a role of your own |
| [roles/](roles/README.md) | Optional roles, ready to copy into `.agents/skills/` |
