"""General-purpose Playwright web QA audit with screenshots, MP4 video, and JSON report."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Target HTTPS/HTTP URL to audit")
    parser.add_argument("--out", type=Path, default=Path(os.environ.get("QA_OUTPUT_DIR", "/home/pwuser/qa-artifacts")))
    parser.add_argument("--max-routes", type=int, default=6)
    parser.add_argument("--no-video", action="store_true")
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--no-mobile", action="store_true")
    parser.add_argument("--timeout-ms", type=int, default=15000)
    return parser.parse_args()


def inspect_page(page):
    return page.evaluate("""() => {
        const imgs = [...document.querySelectorAll('img')];
        const brokenImgs = imgs
            .filter(i => !i.complete || i.naturalWidth === 0)
            .map(i => i.alt || i.src.slice(0, 80));
        const unnamedLinks = [...document.querySelectorAll('a')]
            .filter(a => {
                const text = (a.innerText || '').trim();
                const aria = (a.getAttribute('aria-label') || a.getAttribute('aria-labelledby') || a.getAttribute('title') || '').trim();
                const imgAlt = [...a.querySelectorAll('img')].some(i => (i.getAttribute('alt') || '').trim());
                const svgTitle = [...a.querySelectorAll('svg title')].some(t => (t.textContent || '').trim());
                return !text && !aria && !imgAlt && !svgTitle;
            })
            .map(a => a.getAttribute('href') || '');
        const unnamedButtons = [...document.querySelectorAll('button')]
            .filter(b => {
                const text = (b.innerText || '').trim();
                const aria = (b.getAttribute('aria-label') || b.getAttribute('title') || '').trim();
                return b.offsetParent !== null && !text && !aria;
            })
            .length;
        const links = [...document.querySelectorAll('a')].map(a => ({
            text: (a.innerText || '').trim().slice(0, 60),
            href: a.getAttribute('href') || '',
            fullHref: a.href || '',
        }));
        return {
            title: document.title,
            h1: document.querySelector('h1')?.innerText?.trim() || '',
            imgCount: imgs.length,
            brokenImgs,
            unnamedLinks,
            unnamedButtons,
            overflowX: document.documentElement.scrollWidth > window.innerWidth,
            scrollWidth: document.documentElement.scrollWidth,
            innerWidth: window.innerWidth,
            links,
        };
    }""")


def main():
    args = parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    vid_dir = out / "_raw_videos"
    if not args.no_video:
        vid_dir.mkdir(parents=True, exist_ok=True)

    origin = f"{urlparse(args.url).scheme}://{urlparse(args.url).netloc}"
    report = {
        "url": args.url,
        "environment": {
            "system_ffmpeg": shutil.which("ffmpeg"),
            "cpus": len(os.sched_getaffinity(0)),
            "mem_mb": round(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / (1024 * 1024), 1),
            "disk_free_gb": round(shutil.disk_usage(str(out)).free / (1024 ** 3), 2),
        },
        "checks": [],
        "console_errors": [],
        "console_warnings": [],
        "page_errors": [],
        "failed_requests": [],
        "routes": [],
        "artifacts": [],
    }

    def record(name, status, detail):
        report["checks"].append({"name": name, "status": status, "detail": detail})

    video_path = None
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx_kwargs = {"viewport": {"width": 1280, "height": 720}}
        if not args.no_video:
            ctx_kwargs["record_video_dir"] = str(vid_dir)
            ctx_kwargs["record_video_size"] = {"width": 1280, "height": 720}
        context = browser.new_context(**ctx_kwargs)
        if args.trace:
            context.tracing.start(screenshots=True, snapshots=True)
        page = context.new_page()
        page.set_default_timeout(args.timeout_ms)

        def on_console(msg):
            entry = {"text": msg.text, "url": page.url}
            if msg.type == "error":
                report["console_errors"].append(entry)
            elif msg.type == "warning":
                report["console_warnings"].append(entry)

        page.on("console", on_console)
        page.on("pageerror", lambda exc: report["page_errors"].append({"error": str(exc), "url": page.url}))
        page.on("response", lambda res: report["failed_requests"].append({"url": res.url, "status": res.status}) if res.status >= 400 else None)
        page.on("requestfailed", lambda req: report["failed_requests"].append({"url": req.url, "failure": req.failure}))

        t0 = time.perf_counter()
        resp = page.goto(args.url, wait_until="networkidle")
        load_ms = round((time.perf_counter() - t0) * 1000, 1)
        page.wait_for_timeout(600)
        home = inspect_page(page)
        page.screenshot(path=str(out / "01-home-desktop.png"))

        record("home_load", "pass" if resp and resp.status < 400 else "fail", {
            "status": resp.status if resp else None,
            "load_ms": load_ms,
            "title": home["title"],
            "h1": home["h1"],
        })
        record("desktop_layout_and_images", "pass" if not home["brokenImgs"] and not home["overflowX"] else "fail", {
            "img_count": home["imgCount"],
            "broken_imgs": home["brokenImgs"],
            "overflow_x": home["overflowX"],
            "scroll_width": home["scrollWidth"],
            "inner_width": home["innerWidth"],
        })
        record("accessibility_labels", "pass" if not home["unnamedLinks"] and home["unnamedButtons"] == 0 else "warn", {
            "unnamed_links": home["unnamedLinks"],
            "unnamed_buttons": home["unnamedButtons"],
        })

        # Scroll capture for walkthrough video and visual coverage
        page.evaluate("window.scrollTo(0, document.body.scrollHeight * 0.45)")
        page.wait_for_timeout(500)
        page.screenshot(path=str(out / "02-home-mid.png"))
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(500)
        page.screenshot(path=str(out / "03-home-bottom.png"))

        # Visit unique same-origin internal routes
        internal_urls = sorted({
            l["fullHref"]
            for l in home["links"]
            if l["fullHref"].startswith(origin)
            and "#" not in l["fullHref"]
            and l["fullHref"].rstrip("/") != args.url.rstrip("/")
        })
        for idx, route_url in enumerate(internal_urls[: args.max_routes], start=1):
            try:
                r = page.goto(route_url, wait_until="networkidle")
                page.wait_for_timeout(500)
                info = inspect_page(page)
                shot = f"04-route-{idx}.png"
                page.screenshot(path=str(out / shot))
                report["routes"].append({
                    "url": route_url,
                    "status": r.status if r else None,
                    "title": info["title"],
                    "h1": info["h1"],
                    "overflow_x": info["overflowX"],
                    "broken_imgs": info["brokenImgs"],
                    "unnamed_links": info["unnamedLinks"],
                    "screenshot": shot,
                })
            except Exception as exc:
                report["routes"].append({"url": route_url, "error": str(exc)})

        if report["routes"]:
            routes_ok = all(
                r.get("status") == 200 and not r.get("overflow_x") and not r.get("broken_imgs")
                for r in report["routes"]
            )
            record("internal_routes", "pass" if routes_ok else "fail", report["routes"])

        if args.trace:
            context.tracing.stop(path=str(out / "trace.zip"))
        video_path = page.video.path() if page.video else None
        context.close()

        # Mobile viewport check (390x844)
        if not args.no_mobile:
            m_ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            m_page = m_ctx.new_page()
            m_page.set_default_timeout(args.timeout_ms)
            m_resp = m_page.goto(args.url, wait_until="networkidle")
            m_page.wait_for_timeout(500)
            m_info = inspect_page(m_page)
            m_page.screenshot(path=str(out / "05-home-mobile.png"))
            record(
                "mobile_viewport_390x844",
                "pass" if (m_resp and m_resp.status < 400 and not m_info["overflowX"] and not m_info["brokenImgs"]) else "fail",
                {
                    "status": m_resp.status if m_resp else None,
                    "overflow_x": m_info["overflowX"],
                    "scroll_width": m_info["scrollWidth"],
                    "inner_width": m_info["innerWidth"],
                    "broken_imgs": m_info["brokenImgs"],
                },
            )
            m_ctx.close()

        browser.close()

    # Convert Playwright WebM to GitHub PR-ready H.264 MP4
    if video_path and Path(video_path).exists():
        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg:
            mp4_dst = out / "walkthrough.mp4"
            conv = subprocess.run(
                [
                    ffmpeg, "-y", "-loglevel", "error",
                    "-i", str(video_path),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    str(mp4_dst),
                ],
                capture_output=True, text=True,
            )
            report["video_conversion"] = {"status": "ok" if conv.returncode == 0 else "failed", "stderr": conv.stderr[-300:]}
            if conv.returncode != 0:
                shutil.copy2(video_path, out / "walkthrough.webm")
        else:
            shutil.copy2(video_path, out / "walkthrough.webm")
            report["video_conversion"] = {"status": "skipped", "reason": "system ffmpeg not found; kept webm"}
        shutil.rmtree(vid_dir, ignore_errors=True)

    record(
        "runtime_errors",
        "pass" if not report["console_errors"] and not report["page_errors"] and not report["failed_requests"] else "fail",
        {
            "console_errors": len(report["console_errors"]),
            "page_errors": len(report["page_errors"]),
            "failed_requests": len(report["failed_requests"]),
        },
    )

    for path in sorted(out.iterdir()):
        if path.is_file() and path.name != "report.json":
            report["artifacts"].append({"file": path.name, "bytes": path.stat().st_size})

    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    summary = {
        "url": args.url,
        "checks": [(c["name"], c["status"]) for c in report["checks"]],
        "console_errors": len(report["console_errors"]),
        "page_errors": len(report["page_errors"]),
        "failed_requests": len(report["failed_requests"]),
        "artifacts": [a["file"] for a in report["artifacts"]],
    }
    print(json.dumps(summary, indent=2))
    failed = any(c["status"] == "fail" for c in report["checks"])
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
