"""Run Playwright browser QA, screenshots, and PR-ready MP4 videos on GMI AgentBox v2."""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import shlex
import sys
from uuid import uuid4


SKILL_DIR = Path(__file__).resolve().parents[1]
ASSETS = SKILL_DIR / "assets"
PYTHON = "/opt/agentbox-qa/bin/python"
REMOTE_WORK = "/home/pwuser/qa-work"
REMOTE_ARTIFACTS = "/home/pwuser/qa-artifacts"
ENV_KEYS = ("GMI_SANDBOX_API_KEY", "GMI_SANDBOX_IDC_NAME", "GMI_SANDBOX_TEMPLATE_ID")


def load_local_env():
    """Load GMI settings from nearest project .env without overriding shell values."""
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
            if name in ENV_KEYS and value:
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


def parse_tags(items):
    tags = {"skill": "agentbox-web-qa"}
    for item in items or []:
        key, sep, val = item.partition("=")
        if not sep or not key.strip():
            raise argparse.ArgumentTypeError("Use KEY=VALUE for --tag")
        tags[key.strip()] = val.strip()
    return tags


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)

    sub.add_parser("catalog", help="List available sandbox SKUs for GMI_SANDBOX_IDC_NAME")
    sub.add_parser("templates", help="List existing templates in the configured data center")
    sub.add_parser("sandboxes", help="List active sandboxes in the configured data center")

    tmpl = sub.add_parser("template", help="Build the bundled Playwright + ffmpeg QA template")
    tmpl.add_argument("name", help="Template name (e.g. agentbox-web-qa-medium)")
    tmpl.add_argument("--product", default="gmi.sandbox.medium", help="Catalog SKU (default: gmi.sandbox.medium)")
    tmpl.add_argument("--key", help="Reuse an idempotency key after an interrupted create")
    tmpl.add_argument("--wait", type=positive_seconds, default=600)

    wt = sub.add_parser("wait-template", help="Wait for an existing template build to finish")
    wt.add_argument("id")
    wt.add_argument("--wait", type=positive_seconds, default=600)

    dt = sub.add_parser("delete-template", help="Delete a template by ID")
    dt.add_argument("id")

    smoke = sub.add_parser("smoke", help="Validate a template with the bundled loopback fixture + MP4 video")
    smoke.add_argument("template_id")
    smoke.add_argument("--ttl", type=positive_seconds, default=600)
    smoke.add_argument("--output", type=Path, default=Path("artifacts"))

    audit = sub.add_parser("audit", help="Audit a live URL (desktop + mobile screenshots, MP4 video, JSON report)")
    audit.add_argument("template_id")
    audit.add_argument("url")
    audit.add_argument("--max-routes", type=int, default=6)
    audit.add_argument("--no-video", action="store_true")
    audit.add_argument("--trace", action="store_true")
    audit.add_argument("--no-mobile", action="store_true")
    audit.add_argument("--ttl", type=positive_seconds, default=600)
    audit.add_argument("--seconds", type=positive_seconds, default=240)
    audit.add_argument("--output", type=Path, default=Path("artifacts"))

    run = sub.add_parser("run", help="Upload and run a custom Playwright Python script, collect artifacts, and delete")
    run.add_argument("template_id")
    run.add_argument("script", type=Path, help="Local Python Playwright script writing evidence to $QA_OUTPUT_DIR")
    run.add_argument("--script-arg", action="append", default=[], help="Extra argument forwarded to the script (repeatable)")
    run.add_argument("--ttl", type=positive_seconds, default=900)
    run.add_argument("--seconds", type=positive_seconds, default=300)
    run.add_argument("--output", type=Path, default=Path("artifacts"))

    create = sub.add_parser("create", help="Launch a sandbox for interactive step-by-step QA (remember to delete)")
    create.add_argument("template_id")
    create.add_argument("--ttl", type=positive_seconds, default=1200)
    create.add_argument("--tag", action="append", default=[], help="Metadata KEY=VALUE (repeatable)")

    ex = sub.add_parser("exec", help="Run a shell command inside an active sandbox")
    ex.add_argument("id")
    ex.add_argument("command")
    ex.add_argument("--seconds", type=positive_seconds, default=180)
    ex.add_argument("--detach", action="store_true")

    sub.add_parser("status", help="Print current sandbox state").add_argument("id")
    sub.add_parser("delete", help="Permanently delete a sandbox").add_argument("id")

    for name, help_text in (("put", "Upload a local file"), ("get", "Download a remote file")):
        tr = sub.add_parser(name, help=help_text)
        tr.add_argument("id")
        tr.add_argument("remote", type=remote_path)
        tr.add_argument("local", type=Path)
    return cli


def run_cmd(sandbox, command, seconds, *, detach=False, envs=None):
    execution = sandbox.commands.run(
        command,
        envs=envs,
        execution_timeout_seconds=seconds,
        wait=False,
    )
    if detach:
        print("Command submitted.", flush=True)
        return 0
    completed = execution.wait(timeout=seconds + 20) or execution
    if completed.stdout:
        print(completed.stdout, end="", flush=True)
    if completed.stderr:
        print(completed.stderr, end="", file=sys.stderr, flush=True)
    if completed.stdout_truncated or completed.stderr_truncated:
        print("Command output truncated at 1 MiB. Write large logs to files in $QA_OUTPUT_DIR.", file=sys.stderr)
    code = completed.exit_code
    return code if code is not None and 0 <= code <= 255 else 1


def download_file(sandbox, remote, local):
    local.parent.mkdir(parents=True, exist_ok=True)
    sandbox.files.download(remote, str(local))


def download_artifacts_dir(sandbox, remote_dir, local_dir):
    """List top-level files in remote_dir and download each one to local_dir."""
    ls_cmd = (
        f"python3 -c \"import json, pathlib; p=pathlib.Path({remote_dir!r}); "
        f"print(json.dumps(sorted(f.name for f in p.iterdir() if f.is_file()) if p.exists() else []))\""
    )
    ex = sandbox.commands.run(ls_cmd, execution_timeout_seconds=30, wait=False)
    done = ex.wait(timeout=45) or ex
    files = json.loads((done.stdout or "[]").strip() or "[]")
    local_dir.mkdir(parents=True, exist_ok=True)
    for name in files:
        download_file(sandbox, f"{remote_dir}/{name}", local_dir / name)
    return files


def convert_remaining_webms(sandbox, remote_dir):
    """Transcode any unconverted .webm files in remote_dir into PR-ready H.264 .mp4."""
    script = (
        "import pathlib, shutil, subprocess\n"
        "ff = shutil.which('ffmpeg')\n"
        f"p = pathlib.Path({remote_dir!r})\n"
        "for f in (list(p.glob('*.webm')) if ff and p.exists() else []):\n"
        "    dst = f.with_suffix('.mp4')\n"
        "    if not dst.exists():\n"
        "        subprocess.run([ff, '-y', '-loglevel', 'error', '-i', str(f), "
        "'-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(dst)], check=True)\n"
        "        f.unlink()\n"
    )
    run_cmd(sandbox, f"python3 -c {shlex.quote(script)}", 120)


def with_ephemeral_sandbox(client, template_id, ttl, purpose, not_found, fn):
    sandbox = client.sandboxes.create(
        template_id=template_id,
        timeout=ttl,
        metadata={"skill": "agentbox-web-qa", "purpose": purpose},
    )
    print(f"Sandbox: {sandbox.sandbox_id}", file=sys.stderr, flush=True)
    try:
        sandbox.wait_until_running(timeout=120)
        sandbox.connect()
        return fn(sandbox)
    finally:
        active_error = sys.exc_info()[0]
        try:
            sandbox.delete()
            print(f"Deleted: {sandbox.sandbox_id}", file=sys.stderr, flush=True)
        except not_found:
            pass
        except Exception:
            print(f"Cleanup failed for {sandbox.sandbox_id}. Delete it manually.", file=sys.stderr)
            if active_error is None:
                raise


def dispatch(client, args, not_found):
    action = args.action
    idc = os.getenv("GMI_SANDBOX_IDC_NAME")

    if action == "catalog":
        if not idc:
            print("Set GMI_SANDBOX_IDC_NAME (e.g. us-central-iowa16).", file=sys.stderr)
            return 2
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
        print(f"Idempotency key: {key}", file=sys.stderr, flush=True)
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

    if action == "smoke":
        def do_smoke(sandbox):
            out_dir = args.output / sandbox.sandbox_id
            if run_cmd(sandbox, f"mkdir -p {REMOTE_WORK}", 20):
                return 1
            sandbox.files.upload(str(ASSETS / "web_smoke.py"), f"{REMOTE_WORK}/web_smoke.py")
            rc = run_cmd(sandbox, f"cd {REMOTE_WORK} && {PYTHON} web_smoke.py", 120)
            for name in ("web.png", "smoke.mp4", "trace.zip"):
                try:
                    download_file(sandbox, f"{REMOTE_WORK}/{name}", out_dir / name)
                except not_found:
                    print(f"Missing artifact: {name}", file=sys.stderr)
                    rc = 1
            print(f"Artifacts: {out_dir}")
            return rc

        return with_ephemeral_sandbox(client, args.template_id, args.ttl, "smoke", not_found, do_smoke)

    if action == "audit":
        def do_audit(sandbox):
            out_dir = args.output / sandbox.sandbox_id
            if run_cmd(sandbox, f"mkdir -p {REMOTE_WORK} {REMOTE_ARTIFACTS}", 20):
                return 1
            sandbox.files.upload(str(ASSETS / "web_audit.py"), f"{REMOTE_WORK}/web_audit.py")
            cmd_parts = [PYTHON, f"{REMOTE_WORK}/web_audit.py", args.url, "--out", REMOTE_ARTIFACTS, "--max-routes", str(args.max_routes)]
            if args.no_video:
                cmd_parts.append("--no-video")
            if args.trace:
                cmd_parts.append("--trace")
            if args.no_mobile:
                cmd_parts.append("--no-mobile")
            rc = run_cmd(sandbox, shlex.join(cmd_parts), args.seconds)
            files = download_artifacts_dir(sandbox, REMOTE_ARTIFACTS, out_dir)
            print(f"Artifacts ({len(files)}): {out_dir}", file=sys.stderr)
            return rc

        return with_ephemeral_sandbox(client, args.template_id, args.ttl, "audit", not_found, do_audit)

    if action == "run":
        if not args.script.is_file():
            print(f"Script not found: {args.script}", file=sys.stderr)
            return 2

        def do_run(sandbox):
            out_dir = args.output / sandbox.sandbox_id
            if run_cmd(sandbox, f"mkdir -p {REMOTE_WORK} {REMOTE_ARTIFACTS}", 20):
                return 1
            remote_script = f"{REMOTE_WORK}/{args.script.name}"
            sandbox.files.upload(str(args.script), remote_script)
            cmd_parts = [PYTHON, remote_script] + list(args.script_arg)
            rc = run_cmd(
                sandbox,
                shlex.join(cmd_parts),
                args.seconds,
                envs={"QA_OUTPUT_DIR": REMOTE_ARTIFACTS},
            )
            convert_remaining_webms(sandbox, REMOTE_ARTIFACTS)
            files = download_artifacts_dir(sandbox, REMOTE_ARTIFACTS, out_dir)
            print(f"Artifacts ({len(files)}): {out_dir}", file=sys.stderr)
            return rc

        return with_ephemeral_sandbox(client, args.template_id, args.ttl, "custom-run", not_found, do_run)

    if action == "create":
        tags = parse_tags(args.tag)
        sandbox = client.sandboxes.create(template_id=args.template_id, timeout=args.ttl, metadata=tags)
        print(sandbox.sandbox_id, flush=True)
        sandbox.wait_until_running(timeout=120)
        return 0

    sandbox = client.sandboxes.get(args.id)
    if action == "status":
        print(sandbox.state)
        return 0
    if action == "delete":
        sandbox.delete()
        return 0
    sandbox.connect()
    if action == "exec":
        return run_cmd(sandbox, args.command, args.seconds, detach=args.detach)
    if action == "put":
        sandbox.files.upload(str(args.local), args.remote)
        return 0
    if action == "get":
        download_file(sandbox, args.remote, args.local)
        return 0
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
        print("Install scripts/requirements.txt first (gmi-sandbox-sdk==1.2.1).", file=sys.stderr)
        return 2
    try:
        return dispatch(SandboxClient(), args, NotFoundError)
    except Exception as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
