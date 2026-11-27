## Summary
Briefly explain what this PR adds or fixes.

## Live verification on GMI AgentBox v2
- Data center (`GMI_SANDBOX_IDC_NAME`):
- Preset SKU tested (e.g. `gmi.sandbox.medium`):
- Exact commands run:
- Verified zero active sandboxes after run (`sandboxes` returned `[]`): [ ] Yes

## Checklist
- [ ] Skill is standalone under `skills/agentbox-<use-case>/` (no broken imports to sibling folders)
- [ ] Explicit `--ttl` (`timeout`) set on every sandbox creation
- [ ] Ephemeral sandboxes deleted in a `finally` block
- [ ] No secrets, `.env` files, or bulky test artifacts committed
- [ ] Updated root `README.md` if adding or renaming a skill
