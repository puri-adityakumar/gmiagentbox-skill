# GMI AgentBox QA

Run functional and exploratory QA inside an isolated AgentBox v2 Linux microVM. The repository includes a Codex skill, a reusable sandbox template, a provisioning CLI, and browser and native desktop smoke checks.

| Target | Test driver |
| --- | --- |
| Website or web app | Playwright with Chromium, Firefox, or WebKit. The bundled smoke check uses Chromium. |
| Linux Electron app | Playwright's Node.js Electron driver for renderer tests, or X11 screenshot and keyboard/mouse tools for the actual desktop UI. Bring the Linux app build or its toolchain. |
| Other Linux desktop app | Xvfb, Openbox, xdotool, and scrot. Bring an X11-compatible Linux build and any app dependencies. |
| Windows or macOS desktop app | Use a runner on the matching OS for platform-specific behavior. |

## Use the skill

The skill lives at [skills/gmi-agentbox/SKILL.md](skills/gmi-agentbox/SKILL.md). For project discovery in Codex, copy the whole `skills/gmi-agentbox` directory to `.agents/skills/gmi-agentbox` in the project where you want to use it. Open that project in Codex and try:

> Use $gmi-agentbox to test the login and settings flows on my staging app. Capture screenshots and report any failures with reproduction steps.

For desktop testing, include the Linux build or the commands needed to start it. For login, provide a test account through your usual secret tooling.

## Try the bundled smoke checks

Use Python 3.10 or newer. Set `GMI_SANDBOX_API_KEY` to your GMI **Compute** key and `GMI_SANDBOX_IDC_NAME` to your AgentBox data center identifier. Put them in the Git-ignored `.env` at the project root as one `NAME=value` pair per line, or export them in the shell. Existing shell values take precedence. Create and activate a virtual environment, then run from the repository root:

```sh
cd skills/gmi-agentbox
python -m pip install -r scripts/requirements.txt
python scripts/agentbox.py catalog
python scripts/agentbox.py template agentbox-qa --product YOUR_PRODUCT
python scripts/agentbox.py smoke YOUR_TEMPLATE_ID --mode both --output ../../artifacts
```

Use a product returned by `catalog`. The official small and medium examples are `gmi.sandbox.small` and `gmi.sandbox.medium`. Start with medium for a browser and desktop together if it is available. The template command prints its ID before waiting for the build. The smoke command creates a disposable sandbox, runs a fixture login and native mouse/keyboard check, downloads screenshots and a browser trace, and requests deletion even when a test fails. An explicit lifetime bounds the run if the client is interrupted. Sandbox compute can incur charges.

For a real target, see the [UI testing workflow](skills/gmi-agentbox/references/ui-testing.md). For build readiness, credentials, and platform details, see the [GMI Cloud reference](skills/gmi-agentbox/references/gmi-cloud.md).

## Benchmark sandbox sizes

Build the same QA image for each product you want to compare in one data center. Use the corresponding ready template IDs as inputs:

```sh
python scripts/benchmark.py gmi.sandbox.small=SMALL_TEMPLATE gmi.sandbox.medium=MEDIUM_TEMPLATE --trials 3 --output ../../artifacts/benchmark.jsonl
```

Each trial launches a fresh sandbox, observes startup and command latency, verifies a 1 MiB file round trip, measures a fixed SHA-256 workload and a headless Chromium interaction, then requests deletion. The JSONL report retains individual trials and failures. Client startup timings include network and SDK polling. Check current rates and quotas before running the matrix. The default five-minute lifetime bounds each trial if cleanup is interrupted. Live benchmark results are pending.
