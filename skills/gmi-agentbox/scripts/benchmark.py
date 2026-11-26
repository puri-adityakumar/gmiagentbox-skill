"""Benchmark ready AgentBox v2 QA templates from the same caller."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from random import Random
import sys
from time import perf_counter

from agentbox import ASSETS, PYTHON, load_local_env, positive_seconds


PROBE = "/tmp/agentbox-qa-benchmark.py"
TRANSFER_FILE = "/tmp/agentbox-qa-benchmark.bin"
PAYLOAD = Random(0).randbytes(1024 * 1024)


def case(value):
    product, sep, template = value.partition("=")
    if not (product and sep and template):
        raise argparse.ArgumentTypeError("Use PRODUCT=READY_TEMPLATE_ID")
    return product, template


def run_trial(client, product, template, trial, ttl, not_found):
    row = {
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "product": product,
        "template_id": template,
        "trial": trial,
        "configured_ttl_s": ttl,
    }
    stage = "create"
    sandbox = None
    start = perf_counter()
    try:
        sandbox = client.sandboxes.create(template_id=template, timeout=ttl)
        row["sandbox_id"] = sandbox.sandbox_id
        row["create_ms"] = round((perf_counter() - start) * 1000, 2)
        stage = "readiness"
        sandbox.wait_until_running()
        row["create_to_observed_running_ms"] = round((perf_counter() - start) * 1000, 2)
        stage = "connect"
        sandbox.connect()
        stage = "exec"
        tick = perf_counter()
        noop = sandbox.commands.run("true", execution_timeout_seconds=10, wait=True)
        row["noop_exec_round_trip_ms"] = round((perf_counter() - tick) * 1000, 2)
        if noop.exit_code != 0:
            raise RuntimeError("No-op command did not complete successfully")

        stage = "file_transfer"
        tick = perf_counter()
        sandbox.files.write(TRANSFER_FILE, PAYLOAD)
        row["upload_1mib_ms"] = round((perf_counter() - tick) * 1000, 2)
        tick = perf_counter()
        received = sandbox.files.read(TRANSFER_FILE)
        row["download_1mib_ms"] = round((perf_counter() - tick) * 1000, 2)
        if received != PAYLOAD:
            raise RuntimeError("File transfer content mismatch")

        stage = "browser_probe"
        sandbox.files.upload(str(ASSETS / "benchmark_probe.py"), PROBE)
        probe = sandbox.commands.run(f"{PYTHON} {PROBE}", execution_timeout_seconds=60, wait=False)
        probe = probe.wait(timeout=70) or probe
        for line in (probe.stdout or "").splitlines():
            row.update(json.loads(line))
        row["probe_exit_code"] = probe.exit_code
        if probe.exit_code != 0:
            row["probe_error"] = (probe.stderr or "")[-1000:]
            raise RuntimeError("Probe command did not complete successfully")
        row["result"] = "passed"
    except Exception as error:
        row.update(result="failed", failed_stage=stage, error_type=type(error).__name__)
        if code := getattr(error, "code", None):
            row["error_code"] = code
        print(f"{product} trial {trial} failed during {stage}: {error}", file=sys.stderr)
    finally:
        if sandbox is not None:
            row["client_observed_lifetime_before_delete_s"] = round(perf_counter() - start, 2)
            tick = perf_counter()
            try:
                sandbox.delete()
                row["cleanup"] = "delete_returned"
            except not_found:
                row["cleanup"] = "not_found"
            except Exception as error:
                row["cleanup"] = "failed"
                print(f"Cleanup failed for {sandbox.sandbox_id}: {error}", file=sys.stderr)
            row["delete_round_trip_ms"] = round((perf_counter() - tick) * 1000, 2)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=case, nargs="+", metavar="PRODUCT=READY_TEMPLATE_ID")
    parser.add_argument("--trials", type=positive_seconds, default=3)
    parser.add_argument("--ttl", type=positive_seconds, default=300)
    parser.add_argument("--output", type=Path, required=True, help="New JSON Lines report file")
    args = parser.parse_args()
    load_local_env()
    if not os.environ.get("GMI_SANDBOX_API_KEY"):
        parser.error("Set GMI_SANDBOX_API_KEY in the project .env or shell")
    try:
        from sandbox_sdk import NotFoundError, SandboxClient
    except ImportError:
        parser.error("Install scripts/requirements.txt")
    client = SandboxClient()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    failed = False
    with args.output.open("x", encoding="utf-8") as report:
        for trial in range(1, args.trials + 1):
            for product, template in args.cases:
                print(f"Running {product} trial {trial}", flush=True)
                row = run_trial(client, product, template, trial, args.ttl, NotFoundError)
                report.write(json.dumps(row) + "\n")
                report.flush()
                if row.get("cleanup") == "failed":
                    return 1
                failed |= row["result"] == "failed"
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
