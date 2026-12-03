---
kind: project
id: PROJ-<slug>
slug: <slug>
title: "<display name>"
tracker: "<the project's key or category in the tracker, or null>"
repos:
  - remote: "<git remote, or null>"
    path: "~/<folder>/<repo>"
    integration_branch: "<branch work merges into, e.g. dev>"
    stack: "<language / framework>"
    note: null
environments:
  - name: "<e.g. dev>"
    kind: dev
    note: null
  - name: "<e.g. staging>"
    kind: test
    note: null
  - name: "<e.g. production>"
    kind: prod
    note: "<an environment that serves real users is prod, whatever its name>"
---
# <display name>

<What the project is for, in two or three lines. The owner, if known; otherwise "not set".>

## Open questions

- <none yet>
