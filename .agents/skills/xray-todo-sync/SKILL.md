---
name: xray-todo-sync
description: "Rescan every open to-do, bring its record in line with what actually happened, close what is finished, clean up what is superseded, and give the maintainer one batched list of what still needs them. Use when the maintainer says 'sync the todos', 'what's outstanding', 'clean up todos' or 'todo status'."
---

# Sync the to-dos

Run in the main session. For each topic you act as its owning role (its `role` field): you change the state only of that role's actions, and you add Reply lines elsewhere.

1. **Read the state:** `python3 .agents/tools/todo_list.py` (what waits on the maintainer, what is stuck, ready to close, in progress) and `python3 .agents/tools/check.py`.
2. **Record what already happened.** For each open action, look for its evidence: the git log of this repo and of the product repo, the tracker item, the pages it names. Done and provable: add the `Done YYYY-MM-DD An <role>: <proof>` line. Never write a Done line without proof.
3. **Close what is finished.** An accepted topic with no open action and its "done" met: `status: done` and `Decision YYYY-MM-DD: done by <role>. Proof: …`. Don't ask the maintainer first.
4. **Clean up.** An action made obsolete by later work: propose dropping it, in the batched list. Two topics on one outcome: propose `merge <ID> into <ID>`. A thread past its limit: write its Summary line and move the older lines to `## Thread archive`.
5. **Answer replies.** A topic with `replied` set: the owning role answers with a Reply line and sets `replied: null`.
6. **Report once:** what you recorded and closed (with proof), then one numbered list of everything that waits on the maintainer (topics to accept or reject, gated actions to approve, `decide` actions, proposed drops and merges), each named with its short title and with your recommendation, so the maintainer can answer in one reply ("accept 1 3, approve 2, 4 = b").
7. Finish by the role protocol: `check.py` at 0 errors, and a commit of the changed to-do files by path.
