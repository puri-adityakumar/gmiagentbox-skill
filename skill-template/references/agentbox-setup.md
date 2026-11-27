# GMI AgentBox v2 Setup

- Use a **Compute** API key (`Settings -> Compute -> Access -> API Keys`), not an Inference key.
- Export `GMI_SANDBOX_API_KEY` and `GMI_SANDBOX_IDC_NAME` (for example `us-central-iowa16`).
- Always pass an explicit `timeout` when creating a sandbox so it never auto-renews indefinitely.
- Delete ephemeral sandboxes in a `finally` block and check `client.sandboxes.list()` to confirm zero leftovers.
