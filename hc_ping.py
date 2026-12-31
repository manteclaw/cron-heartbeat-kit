#!/usr/bin/env python3
"""Healthchecks.io ping helper: dead-man's-switch for cron jobs.

Usage: hc_ping.py <job-id> [success|start|fail]
Reads ping URLs from a JSON file: $HC_PINGS_FILE, else pings.json beside
this script. Ping URLs are bearer secrets: keep the file chmod 600 and
never print it. Silent-fail by design: never blocks or fails the calling
job. Exit 0 always except usage error (2). No retries (a 429 stops here).
"""
import json, os, sys, urllib.request

PINGS = os.environ.get("HC_PINGS_FILE") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "pings.json")

def ping_url(job, kind="success", pings_file=None):
    with open(pings_file or PINGS) as f:
        url = json.load(f).get(job)
    if not url:
        return None
    if kind in ("start", "fail"):
        url = url.rstrip("/") + "/" + kind
    return url

def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("usage: hc_ping.py <job-id> [success|start|fail]", file=sys.stderr)
        return 2
    job, kind = argv[0], argv[1] if len(argv) > 1 else "success"
    try:
        url = ping_url(job, kind)
        if url:
            req = urllib.request.Request(
                url, headers={"User-Agent": "cron-heartbeat-kit/1.0"})
            with urllib.request.urlopen(req, timeout=10) as r:
                r.read()
    except Exception:
        pass  # silent-fail: monitoring must never break the job it watches
    return 0

if __name__ == "__main__":
    sys.exit(main())
