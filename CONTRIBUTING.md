# Contributing to GMI AgentBox Skills

Contributions for new GMI AgentBox v2 skills are welcome. The goal is a library of skills that actually work in real runs, not untested templates written from docs alone.

## Rules for every skill in `skills/`

1. **Test it live first.** Run the skill end-to-end on a real GMI AgentBox v2 sandbox before opening a PR. Document real build times, working region names, SDK quirks, and failures you hit along the way.
2. **Keep every skill standalone.** Anyone should be able to copy `skills/<your-skill>/` into `.agents/skills/` without broken imports to parent folders.
3. **One clear job per skill.** Name folders `agentbox-<use-case>` (for example `agentbox-web-qa`, `agentbox-desktop-qa`, `agentbox-coding-sandbox`, `agentbox-parallel-forks`).
4. **Always enforce billing guardrails.**
   - Pass an explicit `timeout` (`--ttl`) on every sandbox creation (omitting it enables infinite 24h auto-renewal).
   - Tag sandboxes with `metadata` (`skill`, `purpose`).
   - Delete ephemeral sandboxes in a `finally` block and verify zero leftovers.
5. **Never commit secrets or test artifacts.** Keep API keys, `.env`, screenshots, and videos out of Git.

## How to add a skill

1. Copy `skill-template/` to `skills/agentbox-<your-use-case>/`.
2. Build and live-test your scripts on AgentBox v2.
3. Fill in `SKILL.md`, `agents/openai.yaml`, `references/`, and `scripts/requirements.txt`.
4. Add your skill to the **Available Skills** table in the root `README.md`.
5. In your PR description, include the exact commands you ran live, the SKU and data center tested, and any gotchas you verified.
