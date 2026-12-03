# Projects

One page per project: `PROJ-<slug>.md` ([format](../../docs/schemas.md#project), [template](../../docs/templates/project.md)). The slug names the project everywhere: in to-dos (`projects:`), reviews and notes.

Each page lists the project's repos (git remote, local folder under `~/…`, integration branch, stack) and its environments, each marked `dev`, `test` or `prod`. The environment kinds decide what agents may do without asking (AGENTS.md, Boundaries): an environment that serves real users is `prod`, whatever its name.

The Project Manager keeps these pages. A session that finds a new repo, a renamed branch or a new environment adds an action for the Project Manager, or fixes it here when the Project Manager is the role it runs as.
