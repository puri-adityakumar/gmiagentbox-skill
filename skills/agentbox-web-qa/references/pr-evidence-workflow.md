# Custom Journeys and PR Evidence Workflow

Use this workflow when testing a specific PR, feature branch preview, or interactive flow and attaching screenshots and video to a GitHub PR.

## Writing a custom journey script

`python scripts/web_qa.py run TEMPLATE_ID ./journey.py --output ./artifacts` uploads `journey.py`, sets `QA_OUTPUT_DIR=/home/pwuser/qa-artifacts`, converts any `.webm` in that folder into H.264 `.mp4`, downloads every file in `$QA_OUTPUT_DIR`, and deletes the sandbox.

Minimal template for `journey.py`:

```python
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(os.environ["QA_OUTPUT_DIR"])
OUT.mkdir(parents=True, exist_ok=True)
VID = OUT / "_raw"
VID.mkdir(exist_ok=True)

report = {"checks": [], "console_errors": [], "page_errors": [], "failed_requests": []}

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(
        viewport={"width": 1280, "height": 720},
        record_video_dir=str(VID),
        record_video_size={"width": 1280, "height": 720},
    )
    page = ctx.new_page()
    page.set_default_timeout(15000)
    page.on("console", lambda m: report["console_errors"].append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: report["page_errors"].append(str(e)))
    page.on("response", lambda r: report["failed_requests"].append({"url": r.url, "status": r.status}) if r.status >= 400 else None)

    page.goto("https://your-preview.example", wait_until="networkidle")
    page.screenshot(path=str(OUT / "01-landing.png"))

    # Add your PR-specific interactions and assertions here
    report["checks"].append({"name": "landing_loaded", "status": "pass"})

    video_file = page.video.path()
    ctx.close()
    browser.close()

# Move the recorded webm into $QA_OUTPUT_DIR so web_qa.py converts it to MP4
if video_file and Path(video_file).exists():
    Path(video_file).rename(OUT / "pr-walkthrough.webm")

(OUT / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
```

## PR evidence checklist

- **Video format:** GitHub PR descriptions and comments play H.264 `.mp4` (`yuv420p`, `+faststart`) inline. `web_qa.py` produces this format automatically.
- **Screenshots:** Capture key states (before/after, error state, mobile `390x844`, and any failing step) with clear numbered filenames (`01-home.png`, `02-playground.png`).
- **Sensitive data:** Use test accounts and synthetic data only. Do not capture real API keys, tokens, or personal emails in screenshots, videos, or traces.
- **PR comment structure:**
  - Target URL and viewport(s) tested
  - Pass / Warn / Fail checklist with exact routes and interactions
  - Any console errors, uncaught exceptions, or failed HTTP requests
  - Attached `.mp4` walkthrough and screenshots
