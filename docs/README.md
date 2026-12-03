# Knowledge map

Where each kind of information lives. Each fact has one owning page; other pages link to it.

| Information | Home | Owner | How it changes |
|---|---|---|---|
| Standing rules for every agent | [AGENTS.md](../AGENTS.md) | maintainer, through `change` actions | Short rules with their source; detail is linked |
| A role's mission, ownership and routine | `.agents/skills/xray-<role>/SKILL.md` | maintainer; the role may fix its own text | Improve in place |
| Reusable procedures | `.agents/skills/xray-<name>/SKILL.md` | the role that runs it | Improve the owning skill, don't add a synonym |
| Projects, their repos and environments | [portfolio/projects/](../portfolio/projects/README.md) | Project Manager | Edited in place |
| Documents kept in other systems | [portfolio/docs/](../portfolio/docs/README.md) | the role in `maintained_by` | One page per document; no copy of its content |
| Goals, features, tasks, bugs | the tracker | Project Manager | Only in the tracker |
| Status reports, resource plan | [delivery/projects/](../delivery/projects/README.md) | Project Manager | One status page per report |
| Development method and AI-effort sizing | [delivery/development/](../delivery/development/ai-effort.md) | Developer | Improve in place |
| Reviews, evals, test plans | [quality/](../quality/README.md) | Quality Engineer | One page per review or run |
| Reviews of this setup; tools | [coe/](../coe/README.md) | Optimizer | One page per review; one `TOOL-` page per tool |
| Lint reports | [coe/lint/](../coe/lint/README.md) | Linter | One page per day |
| Decisions and open questions for the maintainer | [.agents/todos/](../.agents/todos/README.md) | each topic's owning role | Actions and an append-only record |
| What happened and why | [.agents/notes/](../.agents/notes/README.md) | the role that wrote each note | Append only |
| Scheduled jobs | [.agents/jobs/](../.agents/jobs/README.md) | maintainer | Through `change` actions |
| Dated pulls from other systems | [snapshots/](../snapshots/README.md) | the job that pulls them | Never edited; evidence, not state |
| Private inputs, host note | `local-data/` (git-ignored) | — | Never committed |

## The documents here

- [guide.zh.md](guide.zh.md): the detailed guide, in Chinese: every mechanism, why it exists, how to set it up, templates.
- [schemas.md](schemas.md): every page kind and its fields, the to-do format.
- [ids.md](ids.md): ID rules.
- [templates/](templates/README.md): files to copy.

## Evidence rules

- Keep apart when this page was **updated**, when a source was **observed**, and when the source itself **last changed**. Re-reading old content doesn't make its claim newer. A time without a timezone stays as it is; never invent one.
- Label claims when it matters: **Verified** (read from the source of authority), **User-reported**, **Inferred**, **Unknown**, **Conflicted**.
- Reconcile field by field: the tracker for its own fields, approved documents for scope and commitments, the maintainer's explicit decisions for local planning. When authority is unclear, keep both claims with their sources and raise the question; a difference between what someone says and what the tracker shows is a discrepancy, not permission to rewrite the tracker.
- A connected service is not synchronized data: being able to reach a system doesn't mean this repo holds its current state.
- A partial pull never proves a deletion or a closure. State coverage: filters, pages, counts, and what was left out.
- Pilot one source and a small sample before a full import; read back after every write.
