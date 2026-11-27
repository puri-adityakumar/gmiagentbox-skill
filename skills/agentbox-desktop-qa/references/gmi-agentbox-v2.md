# GMI Cloud AgentBox v2 Setup and Live Gotchas

Everything below was verified live against `console.gmicloud.ai/api/v2` using `gmi-sandbox-sdk==1.2.1` on `us-central-iowa16`.

## Credentials and data center

- **Compute API key (not Inference):** Even though AgentBox appears under the **Inference** sidebar in the GMI Console, the SDK requires a **Compute** key from **Settings -> Compute -> Access -> API Keys** (`https://console.gmicloud.ai/user-setting/ce/access/api-keys`).
- **Sandbox billing enablement:** Your organization must have sandbox billing enabled. Otherwise launches fail right away with `Sandbox.BillingNoPermission`.
- **Working data center:** Set `GMI_SANDBOX_IDC_NAME=us-central-iowa16`. Older GMI docs reference `gmi-sandbox-us`, which the live API rejects.
- **Keep keys local:** Put `GMI_SANDBOX_API_KEY` and `GMI_SANDBOX_IDC_NAME` in a Git-ignored `.env` or export them in the shell. Never pass your GMI Compute key into the sandbox environment.

## Sizes and billing

Pay-per-minute while a sandbox is `running`. Templates, paused storage (up to 7 days), and snapshots are $0 during Early Access.

| Product SKU | vCPU | RAM | Disk | Recommendation |
| --- | --- | --- | --- | --- |
| `gmi.sandbox.small` | 1 | 2 GiB | 20 GB | Lightweight checks only |
| `gmi.sandbox.medium` | 2 | 4 GiB | 20 GB | **Default for Playwright + video encoding** |
| `gmi.sandbox.large` | 4 | 8 GiB | 40 GB | Heavy multi-tab or full E2E suites |

Run `python scripts/web_qa.py catalog` to verify active SKUs in your account.

## Live-tested gotchas

1. **System `ffmpeg` is required for PR-ready `.mp4` videos:** `mcr.microsoft.com/playwright/python:v1.64.1-noble` does not ship system `ffmpeg`, and Playwright's bundled `/ms-playwright/ffmpeg-*/ffmpeg-linux` is a stripped WebM-only build that fails on `-movflags` / H.264 `.mp4` encoding. This skill's `assets/Dockerfile` installs system `ffmpeg` so `.webm` recordings convert cleanly to H.264 (`yuv420p`, `+faststart`) inside the sandbox.
2. **Template build time vs. launch time:** Building the Playwright + `ffmpeg` Dockerfile takes ~3 minutes (`build_timeout_sec: 600`). Launching a sandbox from a `ready` template takes ~2 to 3 seconds. Always run `templates` first and reuse an existing ready template ID.
3. **Auto-renew billing trap:** Omitting `timeout` when creating a sandbox gives a 24-hour TTL that auto-renews indefinitely, and there is no idle auto-pause. `scripts/web_qa.py` always sets `--ttl` (explicit `timeout`) and deletes ephemeral sandboxes in `finally`.
4. **Command wait and output caps:** The data-plane sync wait window is capped at 25 seconds, and `stdout`/`stderr` are capped at 1 MiB each. `scripts/web_qa.py` runs commands asynchronously (`wait=False`) and polls for completion. Write large reports to `$QA_OUTPUT_DIR` instead of stdout.
5. **Trace zip size:** Full Playwright tracing (`screenshots=True, snapshots=True`) can produce 20 to 30 MB per minute, and `sandbox.files.download()` buffers the whole file in memory. Keep `--trace` off by default and enable it only when diagnosing a failure.
6. **Outbound internet only:** AgentBox v2 sandboxes have no inbound ports or public IP. They can reach any public/staging HTTPS URL directly; testing a localhost dev server requires deploying a preview or opening an outbound tunnel (such as Tailscale or `cloudflared`).
7. **Pause is a cold start:** Pausing keeps root disk files (except `/tmp`) for up to 7 days, but does not preserve memory or running browser processes.
