---
name: agentbox-web-qa
description: Run Playwright web QA, capture desktop/mobile screenshots, and record PR-ready MP4 walkthrough videos inside isolated GMI Cloud AgentBox v2 sandboxes. Use when testing websites, staging previews, or risky user inputs off your laptop and collecting visual evidence for pull requests.
---

# AgentBox Web QA

Run browser QA inside a disposable GMI Cloud AgentBox v2 Linux microVM (`gmi.sandbox.medium` recommended) and pull back screenshots, an H.264 `.mp4` video ready for GitHub PRs, and a JSON report.

Read [references/gmi-agentbox-v2.md](references/gmi-agentbox-v2.md) for credentials, data center setup, and verified platform gotchas. Read [references/pr-evidence-workflow.md](references/pr-evidence-workflow.md) when writing custom journey scripts or formatting evidence for a GitHub PR.

## Setup (once per machine)

Run commands from this skill directory using a Python 3.10+ virtual environment (macOS system Python 3.9 works with `gmi-sandbox-sdk`, or use `uv venv --python 3.12`):

```sh
python -m pip install -r scripts/requirements.txt
export GMI_SANDBOX_API_KEY="your-compute-api-key"
export GMI_SANDBOX_IDC_NAME="us-central-iowa16"
```

## Workflow

1. **Reuse an existing ready template first.** Building the Playwright + `ffmpeg` template takes ~3 minutes on GMI; launching from a ready template takes ~2 seconds.
   ```sh
   python scripts/web_qa.py templates
   ```
   If no ready `gmi.sandbox.medium` web QA template exists, build one once and qualify it:
   ```sh
   python scripts/web_qa.py template agentbox-web-qa-medium --product gmi.sandbox.medium
   python scripts/web_qa.py smoke TEMPLATE_ID --output ./artifacts
   ```

2. **Run a baseline audit or a custom journey script.**
   - **Quick baseline audit** (desktop + mobile screenshots, same-origin route sweep, console/network error capture, accessibility checks, and `walkthrough.mp4`):
     ```sh
     python scripts/web_qa.py audit TEMPLATE_ID https://your-staging-app.example --output ./artifacts
     ```
   - **Custom PR journey script** (login, forms, playground interactions, XSS/edge-case inputs): write a short Python Playwright script that saves screenshots and video into `os.environ["QA_OUTPUT_DIR"]`, then run:
     ```sh
     python scripts/web_qa.py run TEMPLATE_ID ./journey.py --output ./artifacts
     ```
     Any `.webm` files written to `$QA_OUTPUT_DIR` are automatically converted to GitHub PR-ready H.264 `.mp4` inside the sandbox before download.
   - **Interactive step-by-step exploration:** use `create`, `put`, `exec`, `get`, and `delete` (always pass `--ttl`).

3. **Inspect the visual evidence before reporting.**
   - Open and visually check the downloaded `.png` screenshots (exit code 0 does not catch visual clipping, overlap, or blank sections).
   - Keep credentials, session cookies, and private tokens out of logs, screenshots, videos, and traces.
   - Only pass `--trace` when debugging a failure: full Playwright traces can exceed 20 MB per minute and download into memory.

4. **Confirm clean cloud teardown and write the QA report.**
   - `smoke`, `audit`, and `run` always delete their sandbox in a `finally` block. Verify zero stray sandboxes remain:
     ```sh
     python scripts/web_qa.py sandboxes
     ```
   - Report: target URL, flows exercised, pass/warn/fail results, console/network errors, reproduction steps for any issues, and local paths to screenshots and `walkthrough.mp4`.
