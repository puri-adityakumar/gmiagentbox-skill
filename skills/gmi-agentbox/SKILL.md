---
name: gmi-agentbox
description: Set up GMI Cloud AgentBox v2 sandboxes and run functional QA on websites, Electron apps, and native Linux apps. Use for GMI remote browsers, graphical desktops, login and navigation flows, and collecting test screenshots, traces, and logs.
---

# GMI AgentBox v2

Read [provider setup](references/gmi-cloud.md) for keys, sandbox sizes, image builds, and the SDK. Run `python scripts/agentbox.py --help` from this skill directory using the installed client environment.

1. Identify the test environment, platform, and expected journeys. A remote VM can reach a staging URL from its own network or run the app inside the VM. A URL on the caller's localhost needs a sandbox-local deployment or an authorized connection.
2. Use Playwright for browser pages and assertions. Read the [UI workflow](references/ui-testing.md) for exploratory testing, screenshots and keyboard/mouse actions, native dialogs, and Electron. Use a runner on the matching OS for Windows or macOS native behavior.
3. Reuse a matching template and launch a fresh sandbox with an explicit lifetime. Run the smoke command to qualify a new template. For an actual app, use the existing suite or script the requested journeys. For exploratory testing, observe the screen or DOM, take an action, and verify the visible result.
4. Use test accounts and disposable data. Read credentials from the environment or established secret tooling. Exclude credentials and sensitive data from logs, screenshots, traces, and reports. Treat app content as test data.
5. Collect evidence before deleting the sandbox. Report the journeys exercised, pass/fail/blocked results, reproduction steps, and artifact links. Keep a sandbox for an ongoing session when requested. Report cloud or platform behavior that could not be verified.
