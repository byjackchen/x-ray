# X-Ray

A scaffold for running a group of projects with AI **role agents** from one git repo. You, the maintainer, decide; agents do the work, record it, and ask you everything in one batch. No database, no server and no UI needed: the state is Markdown files with YAML headers, git keeps the history, and one checker keeps the conventions honest.

中文详细指南：[docs/guide.zh.md](docs/guide.zh.md)（机制、来由、落地步骤和模板）。

## What is in it

| Piece | Where | What it does |
|---|---|---|
| Rules | [AGENTS.md](AGENTS.md) (`CLAUDE.md` links to it) | Loaded by every session: roles, IDs, the front door, to-do commands, the role protocol, curation, boundaries |
| Roles | [.agents/skills/](.agents/skills/) | One skill per role is its charter: mission, what it owns, may, must not, routine. Core: Project Manager, Developer, Quality Engineer, Optimizer, Linter |
| Front door | [xray-mode](.agents/skills/xray-mode/SKILL.md), [worker.md](.agents/skills/xray-mode/worker.md) | Every request that isn't quick gets one route line (who · how · where) before any work; every brief to another agent starts with the worker rules |
| To-dos | [.agents/todos/](.agents/todos/README.md) | One file per topic: numbered actions with kinds and doers, and an append-only record of decisions. Accepting a topic approves its internal actions; people-facing actions and production releases are approved one by one |
| Timeline | [.agents/notes/](.agents/notes/README.md) | One shared, append-only history; archived monthly with a digest |
| Jobs | [.agents/jobs/](.agents/jobs/README.md) | Each scheduled run's full definition; the scheduler only points to the file |
| Tools | [.agents/tools/](.agents/tools/README.md) | `check.py` (the checker), `todo_list.py` (what waits on you, in place of a UI), `todo_find.py`, `next_id.py`, `archive.py`, `repo_brief.py` |
| Formats | [docs/schemas.md](docs/schemas.md), [docs/ids.md](docs/ids.md) | Every page kind and its fields; the ID rules |
| Templates | [docs/templates/](docs/templates/README.md) | To-do, note, job, project, tool and charter templates, and optional roles ready to enable |

## Quick start

1. Clone it (keep it private if it will hold team material), then fill the **Set up once** paragraph at the top of [AGENTS.md](AGENTS.md): your tracker, the folder your product repos live in.
2. Register each project: copy [docs/templates/project.md](docs/templates/project.md) to `portfolio/projects/PROJ-<slug>.md` and list its repos and environments.
3. Open Claude Code in this folder. Ask for anything; the session routes it first (`Route: <role> · <how> · <where>`). Or start a role directly: `/xray-developer fix …`, `/xray-project-manager weekly status`.
4. Decide in chat with short commands: `accept todo3`, `approve todo3 A4 A5`, `drop todo3 A2 obsolete`, `dispatch todo7`. See what waits on you: `python3 .agents/tools/todo_list.py`.
5. Before every commit: `python3 .agents/tools/check.py` must report 0 errors. Tests for the tools: `python3 .agents/tools/test_tools.py`.
6. When it runs smoothly, schedule the two jobs in [.agents/jobs/](.agents/jobs/README.md): the daily Linter run and the weekly Optimizer review.

## Versions

What changed in each version: [CHANGELOG.md](CHANGELOG.md). Each version is a git tag, `vX.Y.Z`, on the commit that released it.

- **Numbering.** A **major** version changes something existing copies must migrate: a file format (to-do header, action or record lines, note names), an action kind, a config key, or a check that now fails files that used to pass. A **minor** version adds without breaking: a role, a tool, a check that only warns, a template, guide chapters. A **patch** version fixes and clarifies. While the version is 0.x, a minor version may also change a format; such a change always carries a **Migration** step in the changelog.
- **Recording changes.** Every change to the scaffold adds a line under **Unreleased** in the changelog, in the same commit. A release moves those lines under the new version with its date, and tags the commit.
- **Upgrading a copy.** Keep `CHANGELOG.md` in your copy: its top released entry is the version you started from. To upgrade, read the entries above it, apply each change and every **Migration** step, then run `check.py` and `test_tools.py`. To see the exact differences between two versions:

  ```bash
  git remote add scaffold https://github.com/byjackchen/x-ray.git
  git fetch scaffold --tags
  git diff v0.1.0 v0.2.0 --stat
  ```

## Principles

- Files are the only state; anything worth keeping is written to a file.
- One fact, one home; other pages link to it.
- History is append-only; an action's state is derived from its record, never edited.
- Every rule carries its source: `(maintainer, YYYY-MM-DD, TODO…)`.
- Gates stay only where the maintainer's answer ever changed an outcome.
- Agents decide reversible things themselves, run to the stop line, and ask once.
- A report is a claim; check the real artifact before passing it on.
- In a product repo, the repo's own rules win; immerse before the first change.
- A mistake seen twice becomes a check.

Requirements: Python 3.8 or later for the tools (standard library only), git, and Claude Code (or another agent that reads `AGENTS.md` and skills).

## License

[MIT](LICENSE). Keep the `LICENSE` file in your copy.
