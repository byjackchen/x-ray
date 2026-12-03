# IDs

Two forms, both starting with four capital letters. The prefix list, and the folder each prefix lives in, are in [.agents/config.json](../.agents/config.json); `check.py`, `next_id.py` and `todo_find.py` read it.

## Rules

1. **Counted IDs** (records created over time): prefix + 8 digits, no dash, for example `TODO00000024`. One counter per prefix. The file is `<ID>-<slug>.md` and its header has `id: <ID>`. Take the next number with `python3 .agents/tools/next_id.py <PREFIX>`; it counts the working tree, every local branch and every other worktree, so two worktrees don't hand out the same number. A number is never reused, so counted records are closed, never deleted: `next_id.py` hands out the highest number in use plus one, and deleting the newest file would hand its number out again.
2. **Named IDs** (things with a real name): prefix + `-` + a lowercase slug, for example `PROJ-billing-api`. One page each; the file is `<ID>.md`.
3. **Natural keys get no ID.** A repo is its git remote, a web source its URL, a person their work username, a tracker item its tracker ID.
4. **Numbers mean nothing.** No dates and no hierarchy inside an ID.
5. **Short form in chat.** Zeros and case are optional: `accept todo24` means `TODO00000024`. An unknown ID is reported, never guessed.
6. **History is not rewritten.** Notes and snapshots keep the IDs they were written with. If you ever retire or rename a prefix, add a table below that maps old IDs to new ones.
7. **Take an ID at the last moment,** right before you write the file. If `check.py` reports the number as defined twice, the later file takes the next free number.

| Prefix | Form | What | Folder |
|---|---|---|---|
| `TODO` | counted | To-do (one topic for the maintainer) | `.agents/todos/` |
| `IDEA` | counted | Idea, only with the optional Sourcer role | `discovery/` |
| `PROJ-` | named | Project, with its repos and environments | `portfolio/projects/` |
| `DOCS-` | named | Team document kept in another system (wiki page, shared doc) | `portfolio/docs/` |
| `TOOL-` | named | Tool, with the data it connects to | `coe/tooling/` |

## Examples in documents

`check.py` reports an ID that is referenced but defined nowhere. Write example IDs inside a code span or a code block, as on this page: the check skips code. Files under `docs/templates/` are skipped as a whole.
