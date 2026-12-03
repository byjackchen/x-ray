# Sizing development in AI time

Owned by the Developer. The rule this serves is in [AGENTS.md](../../AGENTS.md#role-protocol), step 6: up to 16 AI hours is one batch, run end to end with one go.

## The unit

- **An AI hour** is an elapsed hour of agent work, from the go to the stop line. Parallel agents count once. Waits on people and on other teams are left out: approvals, another owner's change, an external key.
- **An AI day** is 8 AI hours.
- **The line is 16 AI hours,** two AI days. Up to the line, the work is one batch with no phases. Above it, it runs in batches of up to 16 AI hours, back to back.

Never size in human days or weeks. Agent work is far faster than a human estimate assumes, and a plan sized in human time stops for reviews it doesn't need.

## How to size

1. **List what the plan builds:** repos, layers (backend, frontend, jobs, migrations, infrastructure), each release to an environment, and each migration step (add, switch, remove).
2. **Find the two or three closest past deliveries** in the table below: same repos, same kind of change. Start from their most likely value, the low end of their range.
3. **Adjust with the rules of thumb** (from one setup's measurements; replace them with your own as your table grows):
   - about 1,300 non-test lines changed, plus a similar number of test lines, per AI hour (typically 1,000–1,700);
   - deleting runs at about 11,000 lines an hour;
   - add 0.3–0.5 h for each repo the session hasn't worked in, and 0.3–0.5 h for each release to an environment, pipeline included;
   - add 0.5–1 h for each migration step, with its comparison run.
4. **List waits on people separately.** They split batches; they never add AI hours.
5. **Write one number on the topic,** `estimate_ai_hours`, before the first change, and say the band in the plan.
6. **At close, write `actual_ai_hours`:** the hours from the go to the stop line, from the thread's stamps, waits on people left out.

## Bands

| Band | AI hours |
|---|---|
| XS | up to 1 |
| S | 1–3 |
| M | 3–8 (one AI day) |
| L | 8–16 (two AI days) |
| XL | over 16: split into batches |

## Reference deliveries

Add a row when a development topic closes. Keep about 30 rows: drop the oldest.

| Band | Delivery (topic) | Scope: repos, layers, lines, releases, migrations | Most likely (range) |
|---|---|---|---|
| | | | |

## The accuracy loop

- Every development topic carries `estimate_ai_hours`, and at close `actual_ai_hours` ([format](../../docs/schemas.md#to-do)); `check.py` enforces both.
- `check.py` prints the median actual/estimate across closed development topics.
- The Optimizer reads it every week. When the median leaves 0.67–1.5, it proposes a refit: new rows here, the rules of thumb corrected.
