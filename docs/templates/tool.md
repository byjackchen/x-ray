---
kind: tool
id: TOOL-<slug>
title: "<tool name>"
category: <connector | cli | browser | web | platform | internal>
used_by: [<role id>]
status: configured
verified: null
---
# <tool name>

**Purpose:** <what agents use it for>

**How to use:** <command, connector name, or where it is configured>

**Allowed use:** <reads; which writes, and under which action kind>

**Guard:** <what stops a wrong use: a permission check, a hook, a read-only token>

**State:** <what was exercised, when, and what it returned>

## Data sources

| Source | Access | Scope | Freshness | Verified |
|---|---|---|---|---|
| <system or dataset> | <account, read or write> | <what is covered, what is not> | <live, or how old> | <YYYY-MM-DD, or not yet> |
