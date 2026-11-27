"""Run a browser login/logout and MP4 video smoke check against a loopback fixture."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
from threading import Thread
from urllib.parse import parse_qs
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright


LOGIN = """
<h1>Sign in</h1>
<form method="post" action="/login">
  <label>Email <input name="email" type="email" required></label>
  <label>Password <input name="password" type="password" required></label>
  <button>Sign in</button>
</form>
"""
TOKEN = uuid4().hex


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def html(self, body, status=200):
        payload = f'<!doctype html><html lang="en"><title>QA fixture</title>{body}</html>'.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def redirect(self, location, cookie):
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Set-Cookie", f"{cookie}; Path=/; HttpOnly; SameSite=Strict")
        self.end_headers()

    def do_GET(self):
        if self.path == "/":
            self.html(LOGIN)
        elif self.path == "/account" and self.headers.get("Cookie") == f"session={TOKEN}":
            self.html('<h1>Account</h1><form method="post" action="/logout"><button>Sign out</button></form>')
        elif self.path == "/account":
            self.redirect("/", "session=; Max-Age=0")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/logout":
            self.redirect("/", "session=; Max-Age=0")
            return
        if self.path != "/login":
            self.send_error(404)
            return
        fields = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        if fields == {"email": ["qa@example.test"], "password": ["fixture-password"]}:
            self.redirect("/account", f"session={TOKEN}")
        else:
            self.html('<p role="alert">Invalid credentials</p>' + LOGIN, 401)


def run_browser(url):
    video_dir = Path("videos")
    video_dir.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=str(video_dir),
            record_video_size={"width": 1280, "height": 720},
        )
        context.tracing.start(screenshots=True, snapshots=True)
        page = context.new_page()
        page.set_default_timeout(5000)
        try:
            page.goto(f"{url}/account", timeout=5000)
            expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
            page.get_by_label("Email").fill("qa@example.test")
            page.get_by_label("Password").fill("wrong-password")
            page.get_by_role("button", name="Sign in").click()
            expect(page.get_by_role("alert")).to_have_text("Invalid credentials")
            page.get_by_label("Email").fill("qa@example.test")
            page.get_by_label("Password").fill("fixture-password")
            page.get_by_role("button", name="Sign in").click()
            expect(page.get_by_role("heading", name="Account")).to_be_visible()
            page.reload(timeout=5000)
            expect(page.get_by_role("heading", name="Account")).to_be_visible()
            page.screenshot(path="web.png")
            page.get_by_role("button", name="Sign out").click()
            page.goto(f"{url}/account", timeout=5000)
            expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
        except Exception:
            page.screenshot(path="web.png", timeout=5000)
            raise
        finally:
            context.tracing.stop(path="trace.zip")
            video_path = page.video.path() if page.video else None
            context.close()
            browser.close()

    if video_path and Path(video_path).exists():
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("System ffmpeg is not installed in the template image")
        subprocess.run(
            [
                ffmpeg, "-y", "-loglevel", "error",
                "-i", str(video_path),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                "smoke.mp4",
            ],
            check=True,
        )


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            run_browser(f"http://127.0.0.1:{server.server_port}")
        finally:
            server.shutdown()
            thread.join()
    print("Web smoke passed: login, invalid login, reload, logout, screenshot, trace, and MP4 video.")
