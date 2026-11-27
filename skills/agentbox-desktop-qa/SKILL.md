---
name: agentbox-desktop-qa
description: Run Linux desktop, Electron, and headed GUI QA inside isolated GMI Cloud AgentBox v2 sandboxes using Xvfb, Openbox, xdotool, and scrot. Use when testing native Linux apps, Electron apps, OS dialogs, or pixel-level mouse and keyboard flows off your laptop.
---

# AgentBox Desktop QA

Run virtual X11 Linux desktop and Electron QA inside a GMI Cloud AgentBox v2 microVM (`gmi.sandbox.medium` or `gmi.sandbox.large`) with `Xvfb`, `Openbox`, `xdotool`, and `scrot`.

Read [references/gmi-agentbox-v2.md](references/gmi-agentbox-v2.md) for credentials, data centers, and guardrails. Read [references/ui-testing.md](references/ui-testing.md) for interactive X11 control and Electron compatibility notes.

## Setup (once per machine)

```sh
python -m pip install -r scripts/requirements.txt
export GMI_SANDBOX_API_KEY="your-compute-api-key"
export GMI_SANDBOX_IDC_NAME="us-central-iowa16"
```

## Workflow

1. **Reuse or build the desktop QA template.**
   ```sh
   python scripts/desktop_qa.py templates
   python scripts/desktop_qa.py template agentbox-desktop-qa-medium --product gmi.sandbox.medium
   python scripts/desktop_qa.py smoke TEMPLATE_ID --output ./artifacts
   ```
2. **Launch a sandbox with an explicit `--ttl` and start the X11 display (`:99`).**
   ```sh
   python scripts/desktop_qa.py create TEMPLATE_ID --ttl 1800
   python scripts/desktop_qa.py desktop start SANDBOX_ID --seconds 900
   python scripts/desktop_qa.py desktop ready SANDBOX_ID
   ```
3. **Run your Linux or Electron app and interact through screenshots + input.**
   - Start the app detached with `DISPLAY=:99`.
   - Inspect each screenshot before clicking or typing (`desktop screenshot`, `desktop click`, `desktop key`, `desktop type`).
4. **Download evidence and delete the sandbox.**
   ```sh
   python scripts/desktop_qa.py delete SANDBOX_ID
   python scripts/desktop_qa.py sandboxes
   ```
