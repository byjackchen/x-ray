---
name: xray-mode
description: "The front door for every request that isn't quick: restate the goal, route it in one line (who: the role; how: its routine, a procedure skill or a method; where: here, a role session, or an action for another role), brief whoever else does the work, and follow up. Use for any task in this repo, for /xray-mode followed by a goal, and when the maintainer says 'dispatch', 'send this to the right role' or 'dispatch <ID>'."
---

# X-Ray mode: one front door

A request needs five things decided: what, who, how, where, and the gates. [AGENTS.md](../../../AGENTS.md) and the charters hold the gates, and nothing here changes them. This skill decides the other four in one line, then gets the work done here or hands it out.

**Quick things skip all of it.** An answer, a read, one edit, a handful of tool calls: do it here, with no route line.

## 1. Restate

One line: the goal, and a done check that can pass or fail. If the request has none, say the one you will use. For development, add the size in AI hours ([method](../../../delivery/development/ai-effort.md)): up to 16 is one batch.

## 2. Route

Say one line before any work, so the maintainer can correct it with one word:

```
Route: <role> · <how> · <where>
```

For example `Route: Developer · Bug fix · here`, or `Route: Quality Engineer · Review · session`. The `<where>` is `here`, `session`, or `action for <role>`. Sub-agents are not a where: they are how a session that works here runs the steps it delegates (section 4).

### Who and how

| The task is about | Who | How |
|---|---|---|
| A defect in a product repo the maintainer names | Developer (`/xray-developer`) | Bug fix: reproduce it, find the cause, fix the cause, prove it with a test |
| New behaviour in a product repo | Developer | Feature: plan, build, test, land on the dev environment |
| Restructuring with no change in behaviour | Developer | Refactor: freeze the behaviour with tests first, then change the structure |
| Measured slowness, or improving one metric over time | Developer, with the Quality Engineer measuring | Perf: measure, change one thing, measure again |
| CI gate, code review, health review, regression or user tests, release quality | Quality Engineer (`/xray-quality-engineer`) | The charter's review method |
| Accuracy of an AI feature: evals, datasets, comparing prompts, models or variants | Quality Engineer | Eval |
| Goals, features, dates and dependencies in the tracker; status reports; resource plans; registering a project and its repos | Project Manager (`/xray-project-manager`) | The charter's routine |
| "How does X work", "why is it like this", where something should live | The role that owns the subject; none for a short answer | Investigation: read only, cite what you read |
| Choosing between designs, layouts or approaches | The role that owns the page or repo the decision lands on | Prototype: build the options small, outside product repos, then recommend one |
| A job over 16 AI hours, or one that must wait on another owner partway | The role that owns the outcome | Multi-batch plan: batches of up to 16 AI hours as one topic's actions, run back to back |
| Reviewing this setup: structure, charters, schedules, tools, role performance; a new or changed skill | Optimizer (`/xray-optimizer`) | The charter's routine |
| Validating this repo: links, headers, IDs, skill format, stale to-dos | Linter (`/xray-linter`) | The charter's routine |
| What waits on the maintainer, what is stuck or finished ("sync the todos") | The main session, acting as each topic's owning role | [xray-todo-sync](../xray-todo-sync/SKILL.md) |
| Outside every charter (for example one person's performance) | Nobody | Say so and stop |

When you enable an optional role ([templates](../../../docs/templates/roles/README.md)), add its row: ideas and research to the Sourcer; stakeholders and feedback to the Customer Manager; reporting up, pitches and talks to the Advocator; which development session does what, and what releases when, to the Coordinator.

- **Size before you split.** A job of up to 16 AI hours is one batch however many parts it has: route it by its kind and run it to its stop line.
- **Several independent parts:** one route line per part, one role each. If a part needs another's output, say which one waits.
- **Unclear:** put your best guess in the route line and start, when the work runs here and can be undone. Ask one short question first only before starting sessions, before anything gated, or when no role owns the work. A best guess never widens a gate. When a request names a product and not a repo, say which repo you take it to mean, from its `PROJ-` page.
- **A method can change.** When the work turns out to be a different kind, switch to the method that fits and say so in the report.

### Where: the first rule that matches

1. **The maintainer named it.** "Dispatch", "new session" or "send this to the <role>" means role sessions (section 4). "Here" means here.
2. **You are a role session.** Inside your charter: here. Development in a product repo that the maintainer asks of this session, naming the repo and the work: also here, after the Developer's immersion step. Everything else: an action for the owning role on the matching topic. A role session never starts sessions; when work must run apart, it proposes one.
3. **You are the main session and the work belongs to one role,** or to one role with another's help on a part that depends on it: do it here as that role. Read its charter first, work under the role protocol, and record the work under that role's name.
4. **You are the main session and the work has independent parts for two or more roles:** give the routes and offer one session per role in one line. Start them only on the maintainer's word.

## 3. Brief

Whoever else does the work, a role session or a sub-agent, gets a brief that stands alone:

```
Read <path of this repo>/.agents/skills/xray-mode/worker.md before anything else.
/<role skill> <the goal in one or two sentences>
How: <routine, procedure skill or method>
Context: <what the maintainer said, links to pages here, project slugs, tracker IDs, dates>
Done looks like: <pages to update, notes and actions to write, the check that must pass, what to report>
Authorized: <the maintainer's quoted words for each gated action, or "none">
```

- [worker.md](worker.md) holds the standing rules. Don't retype them; a brief changes one of them only by quoting the maintainer's own words.
- Name every action with its short title: "TODO12 A3 (ship the export button)", never "A3" alone. The session you brief will echo what you write.
- A sub-agent's brief has no role line: it works under your role. Give it file paths, the scope by name, and the check that proves its piece.
- Quote the maintainer's authorization words exactly. Never widen them.
- Before you send a brief, foresee what will block it and settle it with the maintainer in the same message: a sign-in, a route a permission check refuses (see the known-blocked routes in the [tooling registry](../../../coe/tooling/README.md)), an approval the task obviously needs.

## 4. Run

**Here.** Put the method's steps in the task list and work through them under the role protocol.

**Sub-agents.** Sub-agents investigate and implement; you plan, review and verify.

- Code-coupled work goes to one sub-agent. Independent pieces go in parallel. Two writers never touch the same files.
- You own every sub-agent's result: read the diff, run the check yourself, write your own summary. Its report is a claim.
- A sub-agent is not a role. It writes no notes and no to-dos, never asks the maintainer, never starts a session, and never does a gated action. You record its work.
- For a follow-up or a fix round, start a fresh sub-agent with the original brief, the later directions and the earlier report.

**Role sessions ("dispatch").** You are the dispatcher: you don't do the task yourself.

1. One session per role, at most four per dispatch. Each starts with no memory of this conversation, so each brief stands alone.
2. For `dispatch <ID>`: accept the topic if it is still proposed. Send each role only its runnable actions: internal ones not done or dropped, and gated ones that have their approval line. List to the maintainer the gated actions still waiting for approval, and the `decide` and `patch` actions. An open `handoff` is not sent to a role session: start its own session yourself, in the target repo, with its block as the brief.
3. Start each session with the app's session tool (fresh context, named after the role). Without one, give the maintainer `cd <path of this repo> && claude "/xray-<role> <task>"`, one per role.
4. Tell the maintainer which role got which part, and link each session. Send follow-ups for a task to the session that has its context, not to a new one.

## 5. Follow up and finish

- A report is a claim, not proof. Check the changed pages, notes, actions and the diff before you relay it.
- Roll up child sessions in three groups: waiting on you (the exact questions), finished (verified: files, commits, `check.py`), in progress.
- Finish by the role protocol, step 7.
- **Record the route** in the Done line or note of the work: the method, and whether it changed the result. The Optimizer reads these every week.
- **A wrong route is a finding.** Say what the route should have been, re-route, record it, and propose the fix to the table above.
