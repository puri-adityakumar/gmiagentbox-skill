"""Exercise real X11 mouse and keyboard input against a small native app."""

from pathlib import Path
import subprocess
import sys
import time


def fixture(result):
    import tkinter as tk

    window = tk.Tk()
    window.title("AgentBox QA")
    window.geometry("420x230+100+100")
    tk.Label(window, text="Enter the QA phrase").place(x=40, y=35)
    entry = tk.Entry(window)
    entry.place(x=40, y=66, width=300, height=32)
    message = tk.Label(window)
    message.place(x=40, y=166)

    def submit():
        if entry.get() == "Hello AgentBox":
            message.configure(text="Input confirmed")
            window.update_idletasks()
            result.write_text("passed", encoding="utf-8")
        else:
            message.configure(text="Try again")

    tk.Button(window, text="Verify", command=submit).place(x=40, y=112, width=100, height=36)
    window.mainloop()


def wait_for_window(app):
    deadline = time.monotonic() + 10
    while app.poll() is None and time.monotonic() < deadline:
        search = subprocess.run(
            ["xdotool", "search", "--onlyvisible", "--name", "^AgentBox QA$"],
            capture_output=True, text=True, timeout=3,
        )
        if search.returncode == 0 and search.stdout.strip():
            return search.stdout.splitlines()[0]
        time.sleep(0.2)
    raise RuntimeError("The native fixture did not open an X11 window")


def xdotool(*args):
    subprocess.run(["xdotool", *args], timeout=5, check=True)


def run_desktop():
    result = Path("desktop-result.txt")
    result.unlink(missing_ok=True)
    app = subprocess.Popen([sys.executable, __file__, str(result)])
    try:
        window = wait_for_window(app)
        xdotool("windowfocus", "--sync", window)
        xdotool("mousemove", "--window", window, "100", "82", "click", "1")
        xdotool("type", "Hello AgentBox")
        xdotool("mousemove", "--window", window, "90", "130", "click", "1")
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if result.exists() and result.read_text(encoding="utf-8") == "passed":
                print("Desktop smoke passed: click, type, submit, and verify.")
                return
            time.sleep(0.1)
        raise RuntimeError("The native app did not confirm keyboard and mouse input")
    finally:
        try:
            subprocess.run(["scrot", "--overwrite", "desktop.png"], timeout=5, check=True)
        finally:
            if app.poll() is None:
                app.terminate()
            try:
                app.wait(timeout=5)
            except subprocess.TimeoutExpired:
                app.kill()
                app.wait()


if __name__ == "__main__":
    if len(sys.argv) == 2:
        fixture(Path(sys.argv[1]))
    else:
        run_desktop()
