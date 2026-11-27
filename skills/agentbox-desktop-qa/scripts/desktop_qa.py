"""Provision AgentBox v2 sandboxes and run virtual X11 Linux desktop / Electron QA."""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import shlex
import sys
from uuid import uuid4


SKILL_DIR = Path(__file__).resolve().parents[1]
ASSETS = SKILL_DIR / "assets"
SMOKE_DIR = "/home/pwuser/agentbox-desktop-smoke"
PYTHON = "/opt/agentbox-qa/bin/python"
DISPLAY = ":99"
SCREEN = "/home/pwuser/.agentbox-screen.png"
START_DISPLAY = f"""
export DISPLAY={DISPLAY}
if xdpyinfo >/dev/null 2>&1; then
    echo 'Display is already running'
    exit 0
fi
Xvfb "$DISPLAY" -screen 0 1280x800x24 -nolisten tcp &
xpid=$!
until xdpyinfo >/dev/null 2>&1; do
    kill -0 "$xpid" || exit 1
    sleep 0.2
done
openbox &
wait "$xpid"
"""


def load_local_env():
    candidates = [Path.cwd(), SKILL_DIR.parents[1]]
    if SKILL_DIR.parents[1].name == ".agents":
        candidates.append(SKILL_DIR.parents[2])
    seen = set()
    for base in candidates:
        env_file = base / ".env"
        if env_file in seen or not env_file.is_file():
            continue
        seen.add(env_file)
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            name, value = name.strip(), value.strip()
            if name in ("GMI_SANDBOX_API_KEY", "GMI_SANDBOX_IDC_NAME") and value:
                if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                    value = value[1:-1]
                os.environ.setdefault(name, value)


def positive_seconds(value):
    seconds = int(value)
    if seconds <= 0:
        raise argparse.ArgumentTypeError("Use a positive number of seconds")
    return seconds


def remote_path(value):
    path = PurePosixPath(value)
    if not path.is_absolute() or ".." in path.parts or not path.name:
        raise argparse.ArgumentTypeError("Use an absolute sandbox file path")
    return str(path)


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    commands.add_parser("catalog", help="List products for the configured data center")
    commands.add_parser("templates", help="List templates in the configured data center")
    commands.add_parser("sandboxes", help="List active sandboxes in the configured data center")

    template = commands.add_parser("template", help="Build the bundled desktop QA template")
    template.add_argument("name")
    template.add_argument("--product", default="gmi.sandbox.medium")
    template.add_argument("--key", help="Reuse this idempotency key after an ambiguous response")
    template.add_argument("--wait", type=positive_seconds, default=900)

    template_status = commands.add_parser("wait-template", help="Wait for an existing template")
    template_status.add_argument("id")
    template_status.add_argument("--wait", type=positive_seconds, default=900)

    commands.add_parser("delete-template", help="Delete a template by ID").add_argument("id")

    for name in ("create", "smoke"):
        command = commands.add_parser(name, help=f"{name.capitalize()} using a ready template")
        command.add_argument("template_id")
        command.add_argument("--ttl", type=positive_seconds, default=1200)
        if name == "smoke":
            command.add_argument("--output", type=Path, default=Path("artifacts"))

    ex = commands.add_parser("exec", help="Run one shell command inside a sandbox")
    ex.add_argument("id")
    ex.add_argument("command")
    ex.add_argument("--seconds", type=positive_seconds, default=120)
    ex.add_argument("--detach", action="store_true", help="Submit without waiting for completion")

    desktop_cmd = commands.add_parser("desktop", help="Start and operate a virtual Linux desktop")
    controls = desktop_cmd.add_subparsers(dest="control", required=True)
    start = controls.add_parser("start", help=f"Start Xvfb and Openbox on display {DISPLAY}")
    start.add_argument("id")
    start.add_argument("--seconds", type=positive_seconds, default=900)
    controls.add_parser("ready", help="Check display readiness").add_argument("id")
    screenshot = controls.add_parser("screenshot", help="Capture a PNG to the local path")
    screenshot.add_argument("id")
    screenshot.add_argument("local", type=Path)
    click = controls.add_parser("click", help="Click the given screenshot coordinates")
    click.add_argument("id")
    click.add_argument("x", type=int)
    click.add_argument("y", type=int)
    key = controls.add_parser("key", help="Send an X11 key name or chord such as ctrl+a")
    key.add_argument("id")
    key.add_argument("value")
    typing = controls.add_parser("type", help="Type non-secret text")
    typing.add_argument("id")
    typing.add_argument("value")

    commands.add_parser("status", help="Show sandbox state").add_argument("id")
    commands.add_parser("delete", help="Request permanent sandbox deletion").add_argument("id")
    for name, help_text in (("put", "Upload one file"), ("get", "Download one file")):
        transfer = commands.add_parser(name, help=help_text)
        transfer.add_argument("id")
        transfer.add_argument("remote", type=remote_path)
        transfer.add_argument("local", type=Path)
    return cli


def execute(sandbox, command, seconds, *, detach=False):
    execution = sandbox.commands.run(command, execution_timeout_seconds=seconds, wait=False)
    if detach:
        print("Command submitted.", flush=True)
        return 0
    completed = execution.wait(timeout=seconds + 15) or execution
    print(completed.stdout or "", end="", flush=True)
    print(completed.stderr or "", end="", file=sys.stderr, flush=True)
    if completed.stdout_truncated or completed.stderr_truncated:
        print("Command output truncated. Retrieve larger logs as files.", file=sys.stderr)
    print(f"Command status: {completed.status}", file=sys.stderr)
    code = completed.exit_code
    return code if code is not None and 0 <= code <= 255 else 1


def download(sandbox, remote, local):
    local.parent.mkdir(parents=True, exist_ok=True)
    sandbox.files.download(remote, str(local))


def smoke(sandbox, args, not_found):
    paths = args.output / sandbox.sandbox_id
    failed = False
    sandbox.wait_until_running(timeout=120)
    sandbox.connect()
    if execute(sandbox, f"mkdir -p {SMOKE_DIR}", 20):
        return 1
    sandbox.files.upload(str(ASSETS / "desktop_smoke.py"), f"{SMOKE_DIR}/desktop_smoke.py")
    failed |= execute(sandbox, f"cd {SMOKE_DIR} && xvfb-run -a {PYTHON} desktop_smoke.py", 90) != 0
    try:
        download(sandbox, f"{SMOKE_DIR}/desktop.png", paths / "desktop.png")
    except not_found:
        print("Missing artifact: desktop.png", file=sys.stderr)
        failed = True
    print(f"Artifacts directory: {paths}")
    return int(failed)


def launch(client, args, not_found):
    sandbox = client.sandboxes.create(
        template_id=args.template_id,
        timeout=args.ttl,
        metadata={"skill": "agentbox-desktop-qa", "purpose": args.action},
    )
    keep = False
    try:
        print(sandbox.sandbox_id, flush=True)
        if args.action == "smoke":
            return smoke(sandbox, args, not_found)
        sandbox.wait_until_running(timeout=120)
        keep = True
        return 0
    finally:
        if not keep:
            active_error = sys.exc_info()[0]
            try:
                sandbox.delete()
            except not_found:
                pass
            except Exception:
                print(f"Deletion failed for {sandbox.sandbox_id}. Check its state.", file=sys.stderr)
                if active_error is None:
                    raise


def desktop(sandbox, args):
    if args.control == "start":
        return execute(sandbox, START_DISPLAY, args.seconds, detach=True)
    if args.control == "ready":
        return execute(sandbox, f"DISPLAY={DISPLAY} xdpyinfo >/dev/null", 10)
    if args.control == "screenshot":
        code = execute(sandbox, f"DISPLAY={DISPLAY} scrot --overwrite {SCREEN}", 10)
        if code == 0:
            download(sandbox, SCREEN, args.local)
        return code
    if args.control == "click":
        command = ["xdotool", "mousemove", str(args.x), str(args.y), "click", "1"]
    elif args.control == "key":
        command = ["xdotool", "key", "--", args.value]
    else:
        command = ["xdotool", "type", "--", args.value]
    return execute(sandbox, f"DISPLAY={DISPLAY} {shlex.join(command)}", 10)


def dispatch(client, args, not_found):
    action = args.action
    idc = os.getenv("GMI_SANDBOX_IDC_NAME")
    if action == "catalog":
        print(json.dumps(client.product_specifications.list(idc_name=idc), indent=2, default=str))
        return 0
    if action == "templates":
        page = client.templates.list(idc_name=idc, page=1, page_size=50)
        rows = [
            {
                "id": t.template_id,
                "name": t.data.get("name") or getattr(t, "name", None),
                "product": t.data.get("product"),
                "status": str(t.latest_build_status),
                "idc": t.data.get("idc_name"),
            }
            for t in page.items
        ]
        print(json.dumps(rows, indent=2))
        return 0
    if action == "sandboxes":
        page = client.sandboxes.list(idc_name=idc, page=1, page_size=50)
        rows = [
            {
                "id": s.sandbox_id,
                "state": str(s.state),
                "metadata": s.data.get("metadata"),
                "end_at": s.data.get("end_at"),
            }
            for s in page.items
        ]
        print(json.dumps(rows, indent=2))
        return 0
    if action == "template":
        key = args.key or str(uuid4())
        print(f"Template request key: {key}", file=sys.stderr, flush=True)
        template = client.templates.create(
            name=args.name,
            resources={"type": "preset", "product": args.product},
            dockerfile_content=(ASSETS / "Dockerfile").read_text(encoding="utf-8"),
            default_user={"username": "pwuser"},
            idempotency_key=key,
        )
        print(template.template_id, flush=True)
        template.wait_until_ready(timeout=args.wait)
        return 0
    if action == "wait-template":
        client.templates.get(args.id).wait_until_ready(timeout=args.wait)
        return 0
    if action == "delete-template":
        client.templates.get(args.id).delete()
        print(f"Deleted template: {args.id}")
        return 0
    if action in ("create", "smoke"):
        return launch(client, args, not_found)

    sandbox = client.sandboxes.get(args.id)
    if action == "status":
        print(sandbox.state)
        return 0
    if action == "delete":
        sandbox.delete()
        return 0
    sandbox.connect()
    if action == "exec":
        return execute(sandbox, args.command, args.seconds, detach=args.detach)
    if action == "desktop":
        return desktop(sandbox, args)
    if action == "put":
        sandbox.files.upload(str(args.local), args.remote)
    if action == "get":
        download(sandbox, args.remote, args.local)
    return 0


def main():
    args = parser().parse_args()
    load_local_env()
    if not os.environ.get("GMI_SANDBOX_API_KEY"):
        print("Set GMI_SANDBOX_API_KEY (Compute API key) in .env or shell.", file=sys.stderr)
        return 2
    if not os.environ.get("GMI_SANDBOX_IDC_NAME"):
        print("Set GMI_SANDBOX_IDC_NAME (e.g. us-central-iowa16) in .env or shell.", file=sys.stderr)
        return 2
    try:
        from sandbox_sdk import NotFoundError, SandboxClient
    except ImportError:
        print("Install scripts/requirements.txt in the client environment.", file=sys.stderr)
        return 2
    try:
        return dispatch(SandboxClient(), args, NotFoundError)
    except Exception as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
