# Tools

The scripts the roles run, from the repository root. Python 3.8+, standard library only. Every setting (ID prefixes and folders, action kinds, Decision phrases, handoff fields, limits, skip and history paths, the tracker URL pattern) comes from [.agents/config.json](../config.json); change a value there, never in a script. The formats they read and check: [docs/schemas.md](../../docs/schemas.md). The ID rules: [docs/ids.md](../../docs/ids.md). Each script's docstring gives its full usage (`--help`).

| Script | What it does | Reads | Writes |
|---|---|---|---|
| `check.py` | Validates the repository: IDs, links and anchors, to-dos, notes, skills and roles, jobs, contact details. `--todo FILE...` runs only the to-do checks on the given files. Exit 1 on any error | every `.md` file, every text file (for contact details), the config | nothing |
| `next_id.py PREFIX` | Prints the next free counted ID, for example `python3 .agents/tools/next_id.py TODO` | the prefix folder in this working tree, every local branch and every other worktree (git) | nothing |
| `todo_find.py "<words>"` | Ranks the topics a new action may belong to (`--project`, `--link`, `--tracker`, `--todo`, `--all`); run it before creating a to-do | `.agents/todos/` | nothing |
| `todo_list.py` | The overview: waiting on you, owner owes a reply, ready to close, stuck, in progress (`--role ROLE`, `--json`) | `.agents/todos/` | nothing |
| `archive.py` | Moves the notes of past months to `.agents/notes/archive/YYYY-MM/`, rewrites the links to and in them, and writes the month's digest stub (`--dry-run`, `--today`) | `.agents/notes/`, every `.md` file | the moved notes, the files that linked to them, `.agents/notes/digests/YYYY-MM.md` |
| `repo_brief.py <repo folder>` | Lists every source to read before changing a product repo (the Developer's immersion step): git state, the repo's guides, parent folder guides, nested guides (`--touch` marks the folders the work changes), the documents they link to, skills (git-ignored ones too), the repo's Claude memory, entry points, and, for a repo with no guide, other guides that name it (`--top` sets the highest folder) | the repo folder, its parent folders, `~/.claude/projects/` | nothing |
| `common.py` | Shared code, imported by the others: config, the header parser, Markdown helpers (code stripping, GitHub heading anchors, links), ID patterns, to-do parsing with each action's derived state | | |
| `test_tools.py` | The tests of all of the above | throwaway repositories in a temporary folder | nothing in this repository |

## Tests

```
python3 .agents/tools/test_tools.py        # -v names each test
```

Each test builds a throwaway repository in a temporary folder (a config, one role skill, an `AGENTS.md` that names it), copies the tools into it and runs them there. The git test is skipped when git is missing. Run the tests after any change to a tool, then `python3 .agents/tools/check.py`.
