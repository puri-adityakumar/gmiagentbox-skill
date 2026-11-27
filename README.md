<p align="center">
  <img src="docs/assets/banner.png" alt="GMI AgentBox Skills — Isolated Playwright Web QA, Linux Desktop QA & Benchmarks" width="100%" />
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-DDEA4D?style=flat-square&labelColor=0B0C0E" alt="MIT License" /></a>
  <img src="https://img.shields.io/badge/Platform-GMI%20AgentBox%20v2-DDEA4D?style=flat-square&labelColor=0B0C0E" alt="GMI AgentBox v2" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-DDEA4D?style=flat-square&labelColor=0B0C0E" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/Skills-3%20Standalone-DDEA4D?style=flat-square&labelColor=0B0C0E" alt="3 Standalone Skills" />
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-Welcome-DDEA4D?style=flat-square&labelColor=0B0C0E" alt="PRs Welcome" /></a>
</p>

<p align="center">
  <strong>Standalone agent skills for running browser QA, Linux desktop/Electron QA, and compute benchmarks inside isolated GMI Cloud AgentBox v2 microVMs.</strong><br />
  Offload untrusted sites, staging PR previews, and GUI tests off your laptop, pull back screenshots and GitHub PR-ready H.264 <code>.mp4</code> recordings, and automatically destroy every sandbox when done.
</p>

---

## Skills

Every folder under `skills/` is completely standalone (zero cross-folder imports) so you can copy just the skill you need into `.agents/skills/`, `.factory/skills/`, or `.claude/skills/`.

| Skill | Purpose | Entry CLI | Key Outputs |
| --- | --- | --- | --- |
| [**`agentbox-web-qa`**](skills/agentbox-web-qa/SKILL.md) | Headless Playwright web QA, desktop + mobile layout checks, custom PR journeys, and automatic `.mp4` video conversion | `scripts/web_qa.py` | Desktop & mobile `.png`, H.264 `walkthrough.mp4`, `report.json`, optional `trace.zip` |
| [**`agentbox-desktop-qa`**](skills/agentbox-desktop-qa/SKILL.md) | Virtual X11 Linux desktop and Electron GUI QA (`Xvfb`, `Openbox`, `xdotool`, `scrot`) with screenshot-driven click/type/key controls | `scripts/desktop_qa.py` | `desktop.png`, live virtual display screenshots (`1280x800`) |
| [**`agentbox-benchmark`**](skills/agentbox-benchmark/SKILL.md) | Repeatable multi-trial benchmarking across AgentBox presets (`small`, `medium`, `large`) from the same caller | `scripts/benchmark.py` | Per-trial `.jsonl` report (boot, exec, 1 MiB I/O, SHA-256 CPU, Chromium latency) |

---

## Quick Start

### 1. Install a skill

Copy any skill into your coding agent's skills directory (for example Codex, Factory Droid, Claude Code, or Cursor):

```sh
git clone https://github.com/puri-adityakumar/gmiagentbox-skill.git
cp -R gmiagentbox-skill/skills/agentbox-web-qa /path/to/your-project/.agents/skills/agentbox-web-qa
```

### 2. Install the SDK and configure GMI credentials

Use a **Compute** API key from GMI Console (**Settings -> Compute -> Access -> API Keys**), not an Inference key.

```sh
cd skills/agentbox-web-qa
python3 -m pip install -r scripts/requirements.txt

export GMI_SANDBOX_API_KEY="your-compute-api-key"
export GMI_SANDBOX_IDC_NAME="us-central-iowa16"
```

### 3. Run your first sandbox QA

```sh
# 1. Check for an existing ready template, or build the Playwright + ffmpeg template once
python3 scripts/web_qa.py templates
python3 scripts/web_qa.py template agentbox-web-qa-medium --product gmi.sandbox.medium

# 2. Verify the template with the built-in loopback smoke test
python3 scripts/web_qa.py smoke TEMPLATE_ID --output ./artifacts

# 3. Audit any public or staging URL (screenshots + H.264 MP4 + JSON report + auto-delete)
python3 scripts/web_qa.py audit TEMPLATE_ID https://palletface.palletism.art --output ./artifacts

# 4. Or run a custom Playwright journey script for a PR
python3 scripts/web_qa.py run TEMPLATE_ID ./journey.py --output ./artifacts
```

<details>
<summary><strong>Usage examples for <code>agentbox-desktop-qa</code> and <code>agentbox-benchmark</code></strong></summary>

**Linux Desktop / Electron QA (`skills/agentbox-desktop-qa`):**
```sh
python3 scripts/desktop_qa.py template agentbox-desktop-qa-medium --product gmi.sandbox.medium
python3 scripts/desktop_qa.py smoke TEMPLATE_ID --output ./artifacts

# Interactive X11 session (:99)
python3 scripts/desktop_qa.py create TEMPLATE_ID --ttl 1800
python3 scripts/desktop_qa.py desktop start SANDBOX_ID --seconds 900
python3 scripts/desktop_qa.py desktop ready SANDBOX_ID
python3 scripts/desktop_qa.py desktop screenshot SANDBOX_ID ./artifacts/screen.png
python3 scripts/desktop_qa.py desktop click SANDBOX_ID 420 310
python3 scripts/desktop_qa.py delete SANDBOX_ID
```

**Sandbox Preset Benchmark (`skills/agentbox-benchmark`):**
```sh
python3 scripts/benchmark.py \
  gmi.sandbox.small=SMALL_TEMPLATE_ID \
  gmi.sandbox.medium=MEDIUM_TEMPLATE_ID \
  --trials 3 \
  --ttl 300 \
  --output ./artifacts/benchmark.jsonl
```

</details>

---

## Live Example & Verified Results

Output below was captured live by running `skills/agentbox-web-qa` against [`https://palletface.palletism.art`](https://palletface.palletism.art) on **`gmi.sandbox.medium`** (2 vCPU, 4 GiB RAM, 20 GB disk) in `us-central-iowa16`.

| Metric | Measured Live Result |
| --- | --- |
| Template build (`Playwright 1.64.1` + system `ffmpeg`) | `52s` (cached layer) / `~175s` cold build |
| Sandbox launch from ready template | `~2.4s` |
| Home load (`200 OK`) | `1.27s` |
| Images checked / broken | `93` loaded / `0` broken |
| Internal routes verified (`/changelog`, `/docs/`, `/docs/styles/`, `/playground`) | `4 / 4` returned `200`, `0` overflow |
| Console errors / page errors / failed HTTP requests | `0` / `0` / `0` |
| Walkthrough video (`walkthrough.mp4`) | Valid H.264 ISO MP4 (`yuv420p`, `+faststart`, `1.6 MB`) |
| Cloud teardown (`web_qa.py sandboxes`) | `[]` (zero stray sandboxes) |

### Captured Screenshots

<table>
  <tr>
    <td align="center" width="38%">
      <img src="docs/assets/demo-desktop.png" alt="Desktop 1280x720 screenshot captured in AgentBox v2" /><br />
      <sub><strong>Desktop audit (<code>1280x720</code>)</strong><br />0 overflow, 93/93 images loaded</sub>
    </td>
    <td align="center" width="38%">
      <img src="docs/assets/demo-xss-check.png" alt="XSS input safety check screenshot captured in AgentBox v2" /><br />
      <sub><strong>Custom journey (<code>web_qa.py run</code>)</strong><br />XSS seed safely escaped; visual wrap caught</sub>
    </td>
    <td align="center" width="24%">
      <img src="docs/assets/demo-mobile.png" alt="Mobile 390x844 screenshot captured in AgentBox v2" /><br />
      <sub><strong>Mobile (<code>390x844</code>)</strong><br />0 horizontal overflow</sub>
    </td>
  </tr>
</table>

<details>
<summary><strong>Sample JSON output from <code>web_qa.py audit</code></strong></summary>

```json
{
  "url": "https://palletface.palletism.art",
  "checks": [
    ["home_load", "pass"],
    ["desktop_layout_and_images", "pass"],
    ["accessibility_labels", "pass"],
    ["internal_routes", "pass"],
    ["mobile_viewport_390x844", "pass"],
    ["runtime_errors", "pass"]
  ],
  "console_errors": 0,
  "page_errors": 0,
  "failed_requests": 0,
  "artifacts": [
    "01-home-desktop.png",
    "02-home-mid.png",
    "03-home-bottom.png",
    "04-route-1.png",
    "04-route-2.png",
    "04-route-3.png",
    "04-route-4.png",
    "05-home-mobile.png",
    "walkthrough.mp4"
  ]
}
```

</details>

---

## How It Works

```mermaid
flowchart LR
    A[Local Agent / CLI] -->|1. Build once from Dockerfile| B[GMI MicroVM Template]
    B -->|2. ~2s boot with explicit TTL| C[Isolated Linux MicroVM]
    A -->|3. Upload audit or journey script| C
    C -->|4. Playwright / X11 + ffmpeg MP4| D[Artifacts Downloaded Locally]
    C -->|5. Guaranteed finally block| E[Sandbox Deleted]
```

> **Note:** AgentBox v2 runs real **Linux microVMs** (each with its own kernel), not Docker containers. The `Dockerfile` in `assets/` is only the build recipe GMI uses to bake the microVM root disk ahead of time; Docker-in-Docker is not run inside the sandbox.

---

## Built-in Safety & Real-World Guardrails

Every CLI in this repo encodes lessons caught during live AgentBox v2 testing:

- **No runaway billing:** Every sandbox creation passes an explicit `timeout` (`--ttl`), preventing AgentBox v2's default 24-hour auto-renewal loop. Ephemeral runs (`smoke`, `audit`, `run`, `benchmark`) always delete their sandbox inside a `finally` block.
- **GitHub PR-ready video out of the box:** Playwright's base Docker image omits system `ffmpeg`, and its bundled binary cannot encode H.264 `.mp4`. `agentbox-web-qa` installs system `ffmpeg` in its template so recordings automatically transcode to `libx264` (`yuv420p`, `+faststart`) inside the VM.
- **No silent truncation or timeouts:** Commands submit asynchronously (`wait=False`) and poll past GMI's 25-second synchronous limit, writing large reports to `$QA_OUTPUT_DIR` instead of hitting the 1 MiB stdout cap.
- **Credentials stay off the VM:** `GMI_SANDBOX_API_KEY` stays local on the caller and is never passed into sandbox environments or logs.
- **Lean artifact sizes:** Playwright `trace.zip` is opt-in (`--trace`) because full traces can exceed 25 MB per minute.

---

## Repository Structure

```text
gmiagentbox-skill/
├── README.md
├── CONTRIBUTING.md
├── LICENSE
├── docs/
│   └── assets/                        # Banner and verified demo screenshots
├── skills/                            # Standalone, copy-and-use skills
│   ├── agentbox-web-qa/               # Playwright web QA + MP4 recording
│   ├── agentbox-desktop-qa/           # Xvfb / Openbox / Electron desktop QA
│   └── agentbox-benchmark/            # Sandbox preset performance benchmarks
└── skill-template/                    # Starter boilerplate for new skills
```

---

## Contributing

Contributions for new GMI AgentBox v2 skills (coding-agent offload, parallel snapshot forks, CI test runners, etc.) are welcome.

1. Copy [`skill-template/`](skill-template/) into `skills/agentbox-<use-case>/`.
2. Follow the live-test and billing-guardrail rules in [CONTRIBUTING.md](CONTRIBUTING.md).
3. Open a pull request using the built-in PR template with your live verification details.

## License

[MIT](LICENSE)
