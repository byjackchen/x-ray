# Tooling registry

Every tool the agents use, one page each: `TOOL-<slug>.md` ([format](../../docs/schemas.md#tool), [template](../../docs/templates/tool.md)), with what it is for, which roles use it, how to reach it, what it may do, when it was last verified, and which data it connects to (`## Data sources`). Owned by the Optimizer, who re-verifies every tool once a month. A role that starts using a new tool proposes its page.

`status`: `verified` (exercised on the `verified` date), `configured` (set up, not exercised end to end), `installed` (present on the machine only), `conflict` (contradicts a rule; decision pending).

## Which tool for which task

Fill this as you connect systems; each tool's limits are on its page.

| Task | Tool | Note |
|---|---|---|
| Tracker items: read, or write with an approved action | `<tracker connector or CLI>` | The only channel to the tracker; never scrape its UI instead |
| Wiki pages | `<wiki connector>` | New team documents go to the wiki first, then get a `DOCS-` page |
| Chat and messages | `<chat CLI or connector>` | Reading is free; sending is a gated `message` action |
| Pages behind a sign-in, UI tests | the browser built into the agent app | The maintainer signs in before the work starts |
| Public pages (blogs, docs) | a web fetch | Don't open a browser when a fetch will do |
| Product repo code, tests, local stacks | git and the repo's own scripts | Immerse first (the Developer's step 1) |
| Deploy pipelines | `<CI/CD system>` | Running or editing one by hand needs the maintainer's own words |

## Known-blocked routes

Read before you brief a session, so it doesn't stop halfway. Add a row each time a route fails the same way twice.

| Route | What happens | Use instead |
|---|---|---|
| Production reads over SSH or a database shell | The agent's permission check refuses them, even after a yes in chat | The maintainer runs the read-only query and pastes the counts; or a small aggregate-only endpoint in the product |
| Writes to external systems from a session that wasn't told | The permission check asks again in that session | Quote the maintainer's authorization in the brief, and expect one confirmation there |
| Pages behind a single sign-on | The agent lands on a sign-in page | Ask the maintainer to sign in to the agent's browser before the work starts |
| `pkill -f` or `killall` with a pattern | Refused, and dangerous: it kills other agents' processes | Kill by exact PID |
