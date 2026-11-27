# Virtual X11 Desktop and Electron QA Workflow

Run commands below from the `skills/agentbox-desktop-qa` directory. Replace uppercase placeholders with real IDs or commands.

## Linux desktop and headed browser

Start a virtual display (`:99`) and Openbox window manager as a bounded, detached command inside a clean sandbox:

```sh
python scripts/desktop_qa.py create TEMPLATE_ID --ttl 1800
python scripts/desktop_qa.py desktop start SANDBOX_ID --seconds 900
python scripts/desktop_qa.py desktop ready SANDBOX_ID
```

If `desktop ready` runs before Xvfb finishes starting, retry it after a second. Launch your Linux or Electron app in another detached command with `DISPLAY=:99` and a timeout shorter than the sandbox `--ttl`.

For shorter, repeatable checks, run the app and test together under `xvfb-run -a` (as `assets/desktop_smoke.py` does).

Inspect each screenshot before clicking or typing. Coordinates match the `1280x800` sandbox frame, not a scaled preview:

```sh
python scripts/desktop_qa.py desktop screenshot SANDBOX_ID ./artifacts/screen.png
python scripts/desktop_qa.py desktop click SANDBOX_ID 420 310
python scripts/desktop_qa.py desktop key SANDBOX_ID Tab
python scripts/desktop_qa.py desktop type SANDBOX_ID 'sample input'
```

All commands travel through GMI's authenticated sandbox API with no open inbound ports. Delete the sandbox when done.

## Electron and native compatibility

- **Linux Electron:** Run a Linux build with its runtime libraries installed. Use the X11 workflow for pixel-level clicks, OS file pickers, and native dialogs.
- **Software rendering:** The virtual X11 display uses software rendering. Test GPU-dependent apps, Wayland-only apps, audio hardware, or Windows/macOS native apps on matching runners.
