"""Measure a fixed CPU workload and a browser interaction inside a sandbox."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
import shutil
from time import perf_counter

from playwright.sync_api import sync_playwright


def hash_work():
    block = b"x" * (1024 * 1024)
    digest = hashlib.sha256()
    for _ in range(128):
        digest.update(block)


def cpu_rate(workers):
    start = perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(lambda _: hash_work(), range(workers)))
    return round(128 * workers / (perf_counter() - start), 1)


def browser_timings():
    with sync_playwright() as playwright:
        start = perf_counter()
        browser = playwright.chromium.launch(timeout=15000)
        try:
            page = browser.new_page()
            launch_ms = round((perf_counter() - start) * 1000, 2)
            start = perf_counter()
            page.set_default_timeout(5000)
            page.set_content('<button onclick="this.innerText=\'Done\'">Start</button>')
            page.get_by_role("button", name="Start").click()
            page.get_by_role("button", name="Done", exact=True).wait_for()
            page.screenshot(timeout=5000)
            return launch_ms, round((perf_counter() - start) * 1000, 2)
        finally:
            browser.close()


if __name__ == "__main__":
    cores = len(os.sched_getaffinity(0))
    workers = min(cores, 16)
    memory_bytes = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    metrics = {
        "visible_cpus": cores,
        "visible_memory_bytes": memory_bytes,
        "disk_bytes": shutil.disk_usage(os.getcwd()).total,
        "sha256_single_mib_per_s": cpu_rate(1),
        "sha256_parallel_workers": workers,
        "sha256_parallel_mib_per_s": cpu_rate(workers),
    }
    # Keep resource measurements even when a small preset cannot launch Chromium.
    print(json.dumps(metrics), flush=True)
    launch, interaction = browser_timings()
    print(json.dumps({
        "chromium_launch_to_page_ms": launch,
        "chromium_click_and_screenshot_ms": interaction,
    }), flush=True)
