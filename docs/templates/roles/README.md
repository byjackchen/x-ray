# Optional roles

Ready-made charters for roles you may not need on day one. To enable one:

1. Copy its folder into `.agents/skills/` (for example `docs/templates/roles/xray-sourcer/` to `.agents/skills/xray-sourcer/`).
2. Add its row to the roles table in [AGENTS.md](../../../AGENTS.md), with its slash command, and its row to the route table in [xray-mode](../../../.agents/skills/xray-mode/SKILL.md).
3. Create its section folder (for example `discovery/`).
4. Run `python3 .agents/tools/check.py`: it now checks the role too.

| Role | Section | Enable it when |
|---|---|---|
| [Sourcer](xray-sourcer/SKILL.md) | Discovery (`discovery/`) | You want a steady flow of assessed ideas from sources you trust |
| [Customer Manager](xray-customer-manager/SKILL.md) | Delivery (`delivery/customers/`) | Several stakeholders need regular contact, and their feedback should reach the plan |
| [Advocator](xray-advocator/SKILL.md) | Advocacy (`advocacy/`) | You report up, pitch or give talks often enough to want a library of material |
| [Coordinator](xray-coordinator/SKILL.md) | Delivery | Two or more development sessions regularly work in the same repos at once |
