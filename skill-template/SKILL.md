---
name: agentbox-your-skill
description: One-sentence description of what this AgentBox v2 skill does and when an agent should trigger it.
---

# AgentBox Your Skill

Short summary of the job this skill performs on GMI Cloud AgentBox v2.

Read [references/agentbox-setup.md](references/agentbox-setup.md) for credentials, data centers, and guardrails.

## Workflow

1. Check or build the required template/image once and reuse its ID.
2. Launch a sandbox with an explicit `--ttl` (`timeout`) and metadata tags.
3. Execute the task and collect outputs before teardown.
4. Delete the sandbox (including on failure) and confirm no active sandboxes remain.
5. Summarize results, artifacts, and any issues found.
