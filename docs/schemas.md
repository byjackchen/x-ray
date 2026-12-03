# Page formats

Every page a tool reads carries a YAML header between two `---` lines at the top. The header is the only home of its fields: index pages link to the pages and never repeat their status, owner or dates. `null` means "not set" and is never shown as zero. Dates are `YYYY-MM-DD`. Times use the host clock (the clock `date` prints); a time taken from another clock carries its offset, for example `23:40 +08:00`. A project slug is the `slug` of a [project](#project) page; `all` means every project.

The tools in `.agents/tools/` read these formats and `check.py` enforces them. Settings (ID prefixes, action kinds, limits) are in [.agents/config.json](../.agents/config.json). IDs: [ids.md](ids.md).

| Kind | Where | Owner |
|---|---|---|
| [role](#role) | `metadata` of `.agents/skills/xray-<role>/SKILL.md` | maintainer (the Optimizer proposes) |
| [skill](#skill) | `.agents/skills/xray-<name>/SKILL.md` | the role that runs it, or the maintainer |
| [to-do](#to-do) | `.agents/todos/<ID>-<slug>.md` | the role in its `role` field |
| [note](#note) | `.agents/notes/YYYY-MM-DD-HHMM-<role>-<slug>.md` | the role that wrote it |
| [digest](#digest) | `.agents/notes/digests/YYYY-MM.md` | Linter |
| [job](#job) | `.agents/jobs/<task-id>.md` | maintainer |
| [project](#project) | `portfolio/projects/PROJ-<slug>.md` | Project Manager |
| [team document](#team-document) | `portfolio/docs/DOCS-<slug>.md` | the role in `maintained_by` |
| [tool](#tool) | `coe/tooling/TOOL-<slug>.md` | Optimizer |
| [review](#review) | `quality/reviews/<subject>/YYYY-MM-DD.md` | Quality Engineer |
| [COE review](#coe-review) | `coe/reviews/YYYY-MM-DD.md` | Optimizer |
| [lint report](#lint-report) | `coe/lint/YYYY-MM-DD.md` | Linter |
| [idea](#idea) (optional) | `discovery/<ID>-<slug>.md` | Sourcer |
| [snapshot](#snapshot) | `snapshots/<source>/YYYY-MM-DD.json` | the job that pulls it |

## Role

A role's charter is its skill. Besides the skill's own `name` and `description`, the header carries the role's data under `metadata` (all values are strings):

| Field | Meaning |
|---|---|
| `metadata.kind` | `role` |
| `metadata.role` | The role id: the skill's name without `xray-`, for example `project-manager` |
| `metadata.title` | Display name |
| `metadata.section` | The section folder it belongs to, for example `delivery` or `coe` |
| `metadata.owns` | Comma-separated paths the role may edit |
| `metadata.cadence` | When it runs, in words |

Every role is listed in the roles table of [AGENTS.md](../AGENTS.md), by its slash command (`/xray-<role>`). `check.py` enforces both.

## Skill

`.agents/skills/xray-<name>/SKILL.md`. Header: `name` (the folder name), `description` (what it does and when to use it; quote it when it contains `: `, or YAML breaks). A procedure skill says in its text which role runs it. Every skill that isn't a role is routed from the task table in AGENTS.md; `check.py` warns about one that isn't.

## To-do

One topic for the maintainer: one outcome that can be marked done, with every action it needs and its whole thread. Commands: [AGENTS.md, "To-do commands"](../AGENTS.md#to-do-commands).

### Header

| Field | Type | Meaning |
|---|---|---|
| `kind` | `todo` | Required |
| `id` | `TODO` + 8 digits | Prefixes the filename. From `python3 .agents/tools/next_id.py TODO`; never reused |
| `role` | role id | The owning role: keeps the topic's text and its actions current. Other roles append actions and replies |
| `title` | string | A noun phrase naming the subject. Never addressed to a role ("Project Manager: …") |
| `priority` | `high` / `medium` / `low` | `high` only with a deadline set in `due` and its source named in the body |
| `status` | `proposed` / `accepted` / `rejected` / `done` / `merged` | Only the maintainer accepts, rejects or merges; the role records it. The owning role sets `done` itself once nothing is open |
| `merged_into` | `TODO` ID | Required when `status: merged`. The target is not itself merged |
| `created` | date | |
| `due` | date or `null` | |
| `projects` | list of slugs | Optional |
| `replied` | date or `null` | Set when the maintainer replies; the owning role sets it back to `null` when it answers |
| `links` | list of paths or URLs | Evidence. A development topic lists its tracker item here before its first change |
| `estimate_ai_hours` | number or `null` | Development topics: the size in AI hours, set before the first change. Up to 16 is one batch |
| `actual_ai_hours` | number or `null` | Development topics: set at close. Hours of agent work from the go to the stop line, parallel agents counted once, waits on people left out |

A **development topic** is one that changes a product repo or a deployment: its `role` is `developer`, or it has a `handoff` or `release` action. `check.py` requires `estimate_ai_hours` while it is open and `actual_ai_hours` once it is done.

### Body

In this order:

1. `# <title>`, then why the topic exists, the evidence, and what "done" means.
2. `## Actions`: one line per action.
3. `## Handoffs`: only when there is a `handoff` action, one block each.
4. `## Thread archive`: only after the thread was summarized (see below).
5. `## Thread`: the chronological record.

### Action lines

```
- A1 · plan · developer · [Size and plan] Size the fix in AI hours and write the approach.
- A2 · tracker-write · project-manager · [Create the item] Create the tracker item for this fix and put its URL in links.
- A3 · release · developer · [Ship to production] Deploy the verified commit to production.
```

`- An · kind · doer · text`, separated by ` · ` (a middle dot with a space on each side). `An` counts `A1`, `A2` … and is never renumbered or reused in the topic. The doer is a role id or `maintainer`. The text may start with an explicit short title in brackets; without one, views use the first clause. An action that replaces an older one ends with `(replaces An)`.

| Kind | What it is | Approved by |
|---|---|---|
| `research`, `plan` | Read, investigate, write a plan | Accepting the topic |
| `edit` | Change files in the doer's own `owns`; in a development topic, also the product repo and the work the maintainer's request names | Accepting the topic |
| `change` | Change any other page of this repo: another role's pages, AGENTS.md, skills, `.agents/jobs/`, tools | Accepting the topic |
| `tracker-write`, `wiki-write` | A write to the tracker or the wiki, named in the line. Read back after writing, logged as a Done line. A delete still needs its own approval | Accepting the topic |
| `handoff` | Development in another repo, run apart in its own session, from a block under `## Handoffs` | Accepting the topic |
| `patch` | A change to the access settings (`.claude/`, `.mcp.json`): one patch file per topic | The maintainer applying it |
| `decide` | A choice the maintainer makes | The maintainer; or the role, when it is reversible and inside this repo (see "Decided by default") |
| `message`, `meeting`, `publish`, `install` | Anything that reaches people: a message, an invitation, publishing, installing software | Its own `approve`, quoting the maintainer's words |
| `release` | A production deploy or a production data write | Its own `approve`, quoting the maintainer's words |

The gated kinds are the last two rows (`message`, `meeting`, `publish`, `install`, `release`). `accept` never covers them.

### Record lines

Every record is one line, under `## Thread`, in time order. Stamps use the host clock.

| Line | Meaning |
|---|---|
| `Decision YYYY-MM-DD: accepted by the maintainer.` | Topic accepted. For a topic made for the maintainer's own request: `accepted by the maintainer ("<their request>").` |
| `Decision YYYY-MM-DD: rejected by the maintainer. Reason: …` | Topic rejected; its open actions count as dropped |
| `Decision YYYY-MM-DD: done by <role>. Proof: …` | Topic closed by its owner (or `done by the maintainer. Proof: …`) |
| `Decision YYYY-MM-DD: merged into <ID> by the maintainer.` | Topic merged |
| `Decision YYYY-MM-DD An: approved by the maintainer ("<their words>").` | One action approved |
| `Decision YYYY-MM-DD An: dropped by the maintainer. Reason: …` | One action dropped |
| `Decision YYYY-MM-DD An: decided by the maintainer: <choice>.` | A `decide` action settled. Also `decided with the maintainer`, `changed by the maintainer`, `confirmed by the maintainer` |
| `Decision YYYY-MM-DD An: superseded by Am.` | A `release` action replaced by a newer one |
| `Done YYYY-MM-DD An <role>: <proof>` | An action done, with its proof. The maintainer's own: `Done YYYY-MM-DD An maintainer: …` |
| `Done YYYY-MM-DD An <role>: decided by default: <choice> (reversible; the maintainer may override)` | A reversible `decide` action the role settled itself |
| `Reply YYYY-MM-DD HH:MM <role or maintainer>: …` | A message in the thread |
| `Summary YYYY-MM-DD HH:MM <role>: …` | What is in force, where it stands, the open actions by ID |

A Decision line on an action must start with one of the phrases above; anything else is written as a Reply. Every Done line names its action: work outside the listed actions gets its action line first.

### Derived state

An action's state is never written on its line. It comes from the record:

| State | When |
|---|---|
| `proposed` | No record yet. An internal action of an accepted topic may run |
| `approved` | A `Decision … An: approved` line |
| `done` | A `Done … An` line; for a `decide` action also a `decided/changed/confirmed by the maintainer` Decision line |
| `dropped` | A `Decision … An: dropped` or `superseded by` line, or the topic was rejected |

A gated action done without an earlier approval line is an error. A `handoff` is recorded done only by its doer or the maintainer. A topic is `done` only when none of its actions is proposed or approved.

### Handoff blocks

Each `handoff` action has a block under `## Handoffs`: a heading `### An · <repo>: <title>`, then seven fields, each on its own line with its bold label:

- `**Repo:**` the remote, the local path (`~/…`) and the branch to start from;
- `**Goal:**`;
- `**Context:**` evidence as links; self-contained, because the session that runs it has no other context;
- `**Steps and constraints:**`;
- `**Done when:**` checkable criteria;
- `**Verify:**` commands or checks;
- `**Report back:**` what goes in the Done line.

### Long threads

When an open topic's thread passes 40 lines or 15,000 characters since its last Summary line, its owner appends a `Summary` line and moves every earlier thread line, unchanged, to `## Thread archive` just above `## Thread`. Decision and Done lines keep counting wherever they are.

## Note

A timeline entry, `.agents/notes/YYYY-MM-DD-HHMM-<role>-<slug>.md`, named from the host clock. Header: `kind: note`, `role` (a role id, or `main` for a session working without a role), optional `links` (paths, including the to-do it works under). The body says what happened and what was learned. Notes are append-only: a correction is a new note that links back. Each note names the to-do it works under (`check.py` warns otherwise).

Fourteen days after a month ends, `archive.py` moves its notes to `.agents/notes/archive/YYYY-MM/`, rewriting relative links so they still resolve, and writes a digest stub.

## Digest

`.agents/notes/digests/YYYY-MM.md`: `kind: digest`, `month` (`"YYYY-MM"`), `notes` (how many), `summary` (`pending` until the Linter writes it, then `written`). Body: `## Summary` (what was decided and what changed, each with a link to its note) and `## Notes` (every note of the month, linked).

## Job

A scheduled job's whole definition, `.agents/jobs/<task-id>.md`. Header: `kind: job`, `role`, `task_id` (same as the filename and as the scheduler's task), `title`, `schedule` (in words), `status` (`active` / `paused` / `retired`), `created`. The body's `## Instructions` section is what the job runs; the scheduler's task only says to follow this file.

## Project

One page per project: `portfolio/projects/PROJ-<slug>.md`.

| Field | Type | Meaning |
|---|---|---|
| `kind` | `project` | Required |
| `id` | `PROJ-<slug>` | Same as the filename |
| `slug` | string | The ID without `PROJ-`; the name used everywhere the project is named |
| `title` | string | Display name |
| `tracker` | string or `null` | The project's key or category in the tracker |
| `repos` | list | One entry per repo: `remote` (git remote or `null`), `path` (local folder, `~/…`, or `null`; one of the two is required), `integration_branch` (the branch work merges into, or `null`), `stack`, `note` |
| `environments` | list | One entry per environment: `name`, `kind` (`dev` / `test` / `prod`), `note`. An environment that serves real users is `prod`, whatever its name |

The body holds the scope, the owner if known, and open questions.

## Team document

A document kept in another system (a wiki page, a shared doc), registered so it can be found again: `portfolio/docs/DOCS-<slug>.md`. Header: `kind: doc`, `id`, `title` (the document's own title), `platform`, `url`, `purpose` (one line), `maintained_by` (role id or `maintainer`), `projects`, `status` (`active` / `retired`), `verified` (date or `null`). The body says where it sits and which page is the source when a fact appears in two places. No copy of the document's content.

## Tool

`coe/tooling/TOOL-<slug>.md`. Header: `kind: tool`, `id`, `title`, `category` (`connector` / `cli` / `browser` / `web` / `platform` / `internal`), `used_by` (role ids), `status` (`verified`: exercised on the `verified` date; `configured`: set up, not exercised end to end; `installed`: present only; `conflict`: contradicts a rule), `verified` (date or `null`). Body: purpose, how to use, allowed use, guard, current state, and a `## Data sources` section (what it connects to, access, scope, freshness, with dates).

## Review

`quality/reviews/<subject>/YYYY-MM-DD.md`, where the subject is a project slug or a repo name. Header: `kind: review`, `subject`, `type` (`health` / `design` / `change` / `eval`), `date`, `revision` (the commit or environment reviewed), `findings` (list of `{id, severity, title, where, status}`; `severity` is `high` / `medium` / `low`, `status` is `open` / `fixed` / `wontfix`), `scores` (optional map of dimension to `0`–`4`, `unverified` or `na`), `top_risks` (up to three). A score is given only when evidence exists at that level.

## COE review

`coe/reviews/YYYY-MM-DD.md`: `kind: coe-review`, `date`, `scope`, `roles_reviewed` (role ids), `scorecard` (map of role id to `0`–`4` or `null`), `top_findings` (list of strings).

## Lint report

`coe/lint/YYYY-MM-DD.md`: `kind: lint-report`, `date`, `errors` and `warnings` (after the run's fixes), `errors_before` and `warnings_before`, `fixed` (list of short strings), `proposals` (to-do IDs the run added actions to). The body lists what remains.

## Idea

Only with the optional Sourcer role. `discovery/IDEA<8 digits>-<slug>.md`: `kind: idea`, `id`, `title`, `stage` (`new` / `assessed` / `shortlisted` / `promoted` / `parked` / `rejected`), `affects` (project slugs or `[all]`), `value` (`high` / `medium` / `low` / `null`), `effort` (`XS` up to 1 AI hour, `S` 1–3, `M` 3–8, `L` 8–16, `XL` over 16, or `null`), `confidence` (`high` / `medium` / `low` / `null`), `signals` (list of `{url, date}`), `revisit` (date, required when `parked`), `reason` (required when `rejected`), `promoted_to` (the tracker ID it became, required when `promoted`), `created`, `updated`. Only the maintainer promotes.

## Snapshot

`snapshots/<source>/YYYY-MM-DD.json`, written by a scheduled pull, never by hand, with a `last-run.json` beside it that records the latest run's status. A snapshot is dated evidence, never the current state.
