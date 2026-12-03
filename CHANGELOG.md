# Changelog

Every version of this scaffold and what changed in it, newest first. Each version is also a git tag, `vX.Y.Z`, on the commit that released it. How versions are numbered and how to upgrade a copy: [README.md, "Versions"](README.md#versions).

Each entry groups its changes under **Added**, **Changed**, **Fixed** and **Removed**, naming the files. A change that existing copies must act on (a file format, an action kind, a config key, a check that now fails files that used to pass) also gets a **Migration** step.

## Unreleased

Nothing yet. Add each change here, under its group, in the commit that makes it.

## 0.1.1 (2026-12-03)

### Added

- **License:** [LICENSE](LICENSE), MIT. Keep it in your copy ([README.md, "License"](README.md#license)).

### Changed

- [docs/guide.zh.md](docs/guide.zh.md): the folder tree in chapter 6 and step 1 of chapter 44 name the license file.

## 0.1.0 (2026-12-03)

The first public version.

### Added

- **Rules:** [AGENTS.md](AGENTS.md), with `CLAUDE.md` as a link to it: roles, terms, IDs, the front door, to-do commands, the role protocol, several agents on one host, knowledge layers, curation, boundaries.
- **Front door:** [xray-mode](.agents/skills/xray-mode/SKILL.md) (restate, route, brief, run, follow up) and the [worker rules](.agents/skills/xray-mode/worker.md) every brief points to.
- **Core roles:** Project Manager, Developer, Quality Engineer, Optimizer and Linter, one charter each in `.agents/skills/`, linked into `.claude/skills/` so each is a slash command.
- **Optional roles:** Sourcer, Customer Manager, Advocator and Coordinator, ready to enable in [docs/templates/roles/](docs/templates/roles/README.md).
- **Procedure skill:** [xray-todo-sync](.agents/skills/xray-todo-sync/SKILL.md).
- **Formats:** [docs/schemas.md](docs/schemas.md) (every page kind; the to-do format with action kinds, record lines and derived states), [docs/ids.md](docs/ids.md), the knowledge map and evidence rules in [docs/README.md](docs/README.md), and templates in [docs/templates/](docs/templates/README.md).
- **Tools** (Python 3.8 or later, standard library only, settings in [.agents/config.json](.agents/config.json)): `check.py`, `next_id.py`, `todo_find.py`, `todo_list.py`, `archive.py` and `repo_brief.py`, tested by `test_tools.py`. See [.agents/tools/README.md](.agents/tools/README.md).
- **Jobs:** [daily-lint](.agents/jobs/daily-lint.md) and [weekly-optimizer](.agents/jobs/weekly-optimizer.md), both paused until you schedule them.
- **Sizing:** the AI-hour method in [delivery/development/ai-effort.md](delivery/development/ai-effort.md), with an empty reference table to fill from your own deliveries.
- **Guide:** [docs/guide.zh.md](docs/guide.zh.md), the detailed guide in Chinese: every mechanism, why it exists, and how to set it up, in 47 chapters.
