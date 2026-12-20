#!/usr/bin/env python3
"""#181 reproduction: real `abx` commands on stealth-check/www/clipped.html in a throwaway Chrome (port 9335, scratch
profile, probe server on 8781). Clicks each target 8 times and prints every exit code and first line, then what the
page's probe saw (mousedowns that landed on the target, wheel events, programmatic scrolls). Run from the worktree
root, once at the tests commit (main's page.py) and once at the fix:

    uv run --project abx python evidence/issues/181-clipped-click-point/r1-coder/repro.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path.cwd()
RUN = Path(tempfile.mkdtemp(prefix="abx-181-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
WEB = 8781
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="repro181")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[(e\d+)\]')
TARGETS = [("lilink", "link",
            "Quarterly report for the golf course bookings, with every tee time we sold this season.pdf"),
           ("tdlink", "link", "Members list exported from the booking system in December.csv"),
           ("edge", "button", "Edge"), ("beyond", "button", "Beyond"), ("escaped", "button", "Escaped"),
           ("fixed", "button", "Fixed"), ("badge", "link", "Badge link"), ("inlink", "link", "Inline wrapped link")]


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=ROOT, timeout=120)
    return p.returncode, p.stdout.splitlines()[0] if p.stdout else p.stderr.strip()[-200:]


def probe():
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == "clip"]
    return max(rows, key=lambda r: r["wall"])["x"] if rows else {}


def main():
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"),
                            str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        print(f"git HEAD: {head}", flush=True)
        print("open:", abx("open", BASE + "/clipped.html?tag=clip"))
        snap =subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", "snapshot"], env=ENV,
                              capture_output=True, text=True, cwd=ROOT).stdout
        refs = {(m[1], m[2]): m[3] for m in map(REF.match, snap.splitlines()) if m}
        for el, role, name in TARGETS:
            before = probe()
            outcomes = Counter(abx("click", refs.get((role, name), "e0")) for _ in range(8))
            after = probe()
            landed = [c for c in after.get("clicks", [])[len(before.get("clicks", [])):] if c["el"] == el]
            print(f"\n== {el} ({role} {name[:40]!r}, ref {refs.get((role, name))})")
            for (code, line), n in sorted(outcomes.items()):
                print(f"  {n}x exit={code} {line!r}")
            print(f"  probe: mousedowns on {el}={len(landed)} of 8, press x={[c['x'] for c in landed]} "
                  f"wheels {before.get('wheels')} -> {after.get('wheels')} scrollNoWheel={after.get('scrollNoWheel')}",
                  flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()


if __name__ == "__main__":
    main()
