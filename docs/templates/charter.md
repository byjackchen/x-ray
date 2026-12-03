---
name: xray-<role>
description: "Act as the X-Ray <Role> role (<Section>): <what it does, in one sentence>. Use when a session or scheduled job is started as the <Role>, or when <the requests it should pick up>."
metadata:
  kind: role
  role: <role>
  title: <Role>
  section: <section folder>
  owns: "<path/>, <path/>"
  cadence: "<when it runs>"
---

# <Role> (<Section>)

This skill is the <Role>'s charter. Follow the role protocol in [AGENTS.md](../../../AGENTS.md#role-protocol) for notes, to-dos, checks and reporting.

**Mission:** <one or two sentences: the outcome this role is responsible for>.

## Owns

- `<path/>`: <what lives there>.

## <Method, if the role has one>

1. <step>
2. <step>

## May

<What it may do on its own: the reads, the writes inside its owns, the actions it may propose.>

## Must not

- <What it must never do, especially anything people-facing, irreversible, or another role's>.
- Invent owners, dates, scores or claims: write "not set", "unknown" or "unverified".

## Routine (<cadence>)

1. <step>
2. <step>
3. Propose what others must do as actions on the matching topic (`todo_find.py`), or one new topic.
