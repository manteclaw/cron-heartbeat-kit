#!/usr/bin/env python3
"""Create Healthchecks.io checks from a config file, idempotently by name.

Usage:
  HC_API_KEY=... healthchecks_setup.py [--config checks.json]
                                       [--pings-out pings.json]
Config: JSON list of {"name", "period_seconds", "grace_seconds",
"schedule" (cron, optional), "tz" (optional), "paused" (optional bool
for disabled jobs), "tags"/"desc" (optional)}. See checks.example.json.
Writes {name: ping_url} to the pings file, chmod 600. Ping URLs are
bearer secrets; the API key is read from $HC_API_KEY and never printed.
A 429 is a hard stop: no retry.
"""
import argparse, json, os, sys, urllib.request, urllib.error

API = "https://healthchecks.io/api/v3/checks/"

def call(method, url, key, body=None):
    req = urllib.request.Request(
        url, method=method,
        data=json.dumps(body).encode() if body else None,
        headers={"X-Api-Key": key, "Content-Type": "application/json",
                 "User-Agent": "cron-heartbeat-kit/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        if e.code == 429:
            print("429 hard stop"); sys.exit(1)
        return e.code, json.loads(e.read().decode() or "{}")

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="checks.json")
    ap.add_argument("--pings-out", default="pings.json")
    args = ap.parse_args(argv)
    key = os.environ.get("HC_API_KEY", "").strip()
    if not key:
        print("BLOCKER: set HC_API_KEY (Healthchecks Settings -> API Access)")
        return 1
    checks = json.load(open(args.config))
    status, data = call("GET", API, key)
    if status != 200:
        print(f"list checks failed HTTP {status}"); return 1
    existing = {c["name"]: c for c in data.get("checks", [])}
    pings = json.load(open(args.pings_out)) if os.path.exists(args.pings_out) else {}
    created = 0
    for c in checks:
        name = c["name"]
        if name in existing:
            pings[name] = existing[name]["ping_url"]; continue
        body = {"name": name, "timeout": c["period_seconds"],
                "grace": c["grace_seconds"],
                "tags": c.get("tags", "cron"), "desc": c.get("desc", "")}
        if c.get("schedule"):
            body["schedule"] = c["schedule"]; body["tz"] = c.get("tz", "UTC")
        status, resp = call("POST", API, key, body)
        if status not in (200, 201):
            print(f"create {name} failed HTTP {status}"); return 1
        pings[name] = resp["ping_url"]; created += 1
        if c.get("paused") and resp.get("uuid"):
            call("POST", f"{API}{resp['uuid']}/pause", key)
    with open(args.pings_out, "w") as f:
        json.dump(pings, f, indent=1)
    os.chmod(args.pings_out, 0o600)
    print(f"checks total {len(pings)} created {created} pings saved chmod 600")
    return 0

if __name__ == "__main__":
    sys.exit(main())
