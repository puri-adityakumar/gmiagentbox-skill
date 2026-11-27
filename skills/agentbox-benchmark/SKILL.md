---
name: agentbox-benchmark
description: Benchmark GMI Cloud AgentBox v2 sandbox sizes (small, medium, large) from the same caller. Measures create and boot latency, exec round-trip, 1 MiB file upload/download speed, visible CPU/RAM/disk, single and parallel SHA-256 CPU throughput, and Chromium launch plus interaction timings into a JSONL report.
---

# AgentBox Benchmark

Compare ready GMI Cloud AgentBox v2 templates across presets (for example `gmi.sandbox.small`, `gmi.sandbox.medium`, and `gmi.sandbox.large`) under identical network conditions.

Read [references/gmi-agentbox-v2.md](references/gmi-agentbox-v2.md) for credentials, data centers, and guardrails.

## Setup (once per machine)

```sh
python -m pip install -r scripts/requirements.txt
export GMI_SANDBOX_API_KEY="your-compute-api-key"
export GMI_SANDBOX_IDC_NAME="us-central-iowa16"
```

## Workflow

1. Pass one or more `PRODUCT=READY_TEMPLATE_ID` pairs (built with Playwright at `/opt/agentbox-qa/bin/python`, such as from `agentbox-web-qa` or `agentbox-desktop-qa`):
   ```sh
   python scripts/benchmark.py \
     gmi.sandbox.small=SMALL_TEMPLATE_ID \
     gmi.sandbox.medium=MEDIUM_TEMPLATE_ID \
     --trials 3 \
     --ttl 300 \
     --output ./artifacts/benchmark.jsonl
   ```
2. Each trial measures and writes one JSON line:
   - `create_ms` and `create_to_observed_running_ms`
   - `noop_exec_round_trip_ms`
   - `upload_1mib_ms` and `download_1mib_ms`
   - `visible_cpus`, `visible_memory_bytes`, `disk_bytes`
   - `sha256_single_mib_per_s` and `sha256_parallel_mib_per_s`
   - `chromium_launch_to_page_ms` and `chromium_click_and_screenshot_ms`
   - `delete_round_trip_ms` and `cleanup` status
3. Every trial deletes its sandbox in `finally`. Confirm zero leftovers after the run.
