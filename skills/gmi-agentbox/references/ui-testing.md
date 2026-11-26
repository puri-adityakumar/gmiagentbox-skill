# Functional and exploratory UI testing

Run commands below from the skill directory. Replace uppercase placeholders with real IDs or commands. The same workflow works for an app deployed to a reachable staging URL and for an app started inside the sandbox. To use a local build, upload just the necessary artifacts or retrieve them from an approved CI or repository source. The VM's loopback belongs to the VM.

## Browser

Use the app's existing Playwright suite if available. For a new flow, use the bundled Python Playwright browser runtime at `/opt/agentbox-qa/bin/python`. Write a short script against role and label locators, record relevant screenshots, and assert outcomes like invalid-login feedback, a successful login, the expected account view, and logout. Include the test browser and starting state in the report. Use Playwright's DOM snapshot or a screenshot to explore, then turn reproducible failures into checks when the user requests regression coverage. [Playwright Python docs](https://playwright.dev/python/docs/intro)

```sh
python scripts/agentbox.py create TEMPLATE_ID --ttl 1800
python scripts/agentbox.py put SANDBOX_ID /home/pwuser/check.py ./check.py
python scripts/agentbox.py exec SANDBOX_ID '/opt/agentbox-qa/bin/python /home/pwuser/check.py' --seconds 300
python scripts/agentbox.py get SANDBOX_ID /home/pwuser/result.png ./artifacts/result.png
python scripts/agentbox.py delete SANDBOX_ID
```

Save output to the remote path you plan to retrieve. A trace may contain credentials, cookies, DOM state, and request data. Keep saved evidence scoped to what can be shared.

## Linux desktop and headed browser

For an agent that needs to interact like a person, start a display and window manager as a bounded, detached command. Use a clean sandbox and a display number dedicated to the session.

```sh
python scripts/agentbox.py create TEMPLATE_ID --ttl 1800
python scripts/agentbox.py desktop start SANDBOX_ID --seconds 900
python scripts/agentbox.py desktop ready SANDBOX_ID
```

If the readiness check lands before the display starts, retry it briefly. Launch your Linux app from another detached command with `DISPLAY=:99` and a timeout shorter than the sandbox lifetime. For a headed Chromium session you can use `DISPLAY=:99 /opt/agentbox-qa/bin/playwright open --browser chromium YOUR_STAGING_URL` as the app command. For shorter, reproducible desktop tests, run the app and test together with `xvfb-run -a` as the provided smoke check does.

Inspect the screenshot locally before choosing an action. Use the sandbox frame's actual pixel coordinates, which may differ from a scaled preview. Re-capture after each action to check focus, state changes, and modal dialogs.

```sh
python scripts/agentbox.py desktop screenshot SANDBOX_ID ./artifacts/screen.png
python scripts/agentbox.py desktop click SANDBOX_ID 420 310
python scripts/agentbox.py desktop key SANDBOX_ID Tab
python scripts/agentbox.py desktop type SANDBOX_ID 'sample input'
```

For login or other sensitive inputs, use the application's test fixtures or a remote test process that already has credentials in its environment. Use local visual inspection, or an available image-capable agent to read downloaded screenshots. The commands above use the sandbox's authenticated API and require no exposed desktop service. Save evidence and delete the sandbox when the session is complete.

## Electron and native compatibility

- For Linux Electron, run a Linux build with its runtime dependencies. Playwright's Node.js Electron API is experimental and works with renderer windows when the app supports its launch requirements. Use the X11 workflow for independent pixel-based interaction and OS dialogs. [Playwright Electron docs](https://playwright.dev/docs/api/class-electron)
- The display is virtual X11 with software rendering. Check apps that require GPU acceleration, Wayland, sound devices, hardware peripherals, or a specific system integration on a runner with those capabilities. Windows and macOS native testing needs a runner on the target OS.
