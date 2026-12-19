"""Check 113 (#164 V1, "a focusable icon that focuses its field 100 ms after the click: every key lands in that
field") repeated with t_abx.py's own commands and its own key window: open index.html?tag=it, snapshot, type
"late" on the Late icon and wait until latefield reads "late", then type "late" on the Late tab icon and wait until
latefield2 reads "late". Pass = that second type exits 0 and every key the probe logged from 300 ms before it
started to 300 ms after it ended landed in latefield2 (t_abx.py in_window/keys_in). Also prints the gap between
the first type's last keyup and the second type's start, the race #209 describes. Throwaway Chrome on CDP 9342,
local server on 8795, scratch folder argv[1]. Run from the worktree root:
uv run --project abx python <this file> <scratch dir> [repeats]."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path.cwd()
SCRATCH, N = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 3
CDP, WEB = 9342, 8795
BASE = f"http://127.0.0.1:{WEB}"
PROFILE, HOME, LOG = SCRATCH / "profile", SCRATCH / "home", SCRATCH / "probe.jsonl"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT="it")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[(e\d+)\]')


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=ROOT)
    t1 = time.time()
    print(f"$ abx {' '.join(a)}  [exit {p.returncode}] [{t1 - t0:.2f}s] [t0={t0:.3f}]\n{p.stdout}", flush=True)
    return p, t0, t1


def latest_per_page():
    best = {}
    for ln in LOG.read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if "pid" in l and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return list(best.values())


def field(name):
    ls = [l for l in latest_per_page() if l.get("page", "").endswith("index.html") and l.get("tag") == "it"]
    return max(ls, key=lambda l: l["wall"])["fields"].get(name) if ls else None


def wait_for(fn, timeout=5.0):
    end = time.time() + timeout
    while not (v := fn()) and time.time() <= end:
        time.sleep(0.25)
    return v


def ref(snap, role, name):
    return next((m[3] for m in map(REF.match, snap.splitlines()) if m and m[1] == role and m[2] == name), "e0")


srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                        str(LOG), str(WEB)])
try:
    time.sleep(1)
    results = []
    for i in range(N):
        print(f"--- repeat {i + 1} of {N}; load {subprocess.run(['sysctl', '-n', 'vm.loadavg'], capture_output=True, text=True).stdout.strip()}")
        abx("open", f"{BASE}/index.html?tag=it")
        s = abx("snapshot")[0].stdout
        abx("type", ref(s, "button", "Late icon"), "late")
        typed1 = wait_for(lambda: field("latefield") == "late")
        p, t0, t1 = abx("type", ref(s, "button", "Late tab icon"), "late")
        typed2 = wait_for(lambda: field("latefield2") == "late")
        keys = sorted((k for l in latest_per_page() for k in l["x"]["keys"]
                       if t0 * 1000 - 300 <= k.get("wall", 0) <= t1 * 1000 + 300), key=lambda k: k["t"])
        last_up = max((k["wall"] for l in latest_per_page() for k in l["x"]["keys"]
                       if k["el"] == "latefield" and k["ty"] == "u"), default=None)
        ok = p.returncode == 0 and typed1 and typed2 and bool(keys) and all(k["el"] == "latefield2" for k in keys)
        results.append(ok)
        gap = f"{t0 * 1000 - last_up:.0f} ms" if last_up else "n/a"
        print(f"keys={[(k['ty'], k['key'], k['el']) for k in keys][:10]}\nfirst type's last keyup to second type's "
              f"start: {gap} (window lead pad 300 ms)\nrepeat {i + 1}: {'PASS' if ok else 'FAIL'}\n", flush=True)
    print(f"RESULT: {results.count(False)} of {N} failed")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
