"""Check 113 (#164 V1, "a focusable icon that focuses its field 100 ms after the click: every key lands in that field")
repeated with t_abx.py's own commands and its own predicate: open index.html?tag=it, snapshot, `type <Late icon> late`
(check 112), then `type <Late tab icon> late`; pass = exit 0, latefield2 == "late", and every key the probe logged in
the command's window (t0 - 300 ms .. t1 + 300 ms, as t_abx.py's in_window) is on latefield2.
Throwaway Chrome on CDP 9341, local server on 8785, scratch folder argv[1].
Run from the worktree root: uv run --project abx python <this file> <scratch dir> [repeats]."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path.cwd()
SCRATCH, N = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 3
CDP, WEB = 9341, 8785
BASE = f"http://127.0.0.1:{WEB}"
PROFILE, HOME, LOG = SCRATCH / "profile", SCRATCH / "home", SCRATCH / "probe.jsonl"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
LOG.touch()
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT="it")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[(e\d+)\]')


class R:
    pass


def abx(*a):
    r = R()
    r.t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=ROOT)
    r.t1, r.code, r.out = time.time(), p.returncode, p.stdout
    print(f"$ abx {' '.join(a)}  [exit {p.returncode}] [{r.t1 - r.t0:.2f}s]\n{p.stdout}", flush=True)
    return r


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


def keys_in(r, pad_ms=300):
    return sorted((k for l in latest_per_page() for k in l["x"]["keys"]
                   if r.t0 * 1000 - pad_ms <= k.get("wall", 0) <= r.t1 * 1000 + pad_ms), key=lambda k: k["t"])


def field(name):
    ls = [l for l in latest_per_page() if l.get("page", "").endswith("index.html") and l["tag"] == "it"]
    return max(ls, key=lambda l: l["wall"])["fields"].get(name) if ls else None


def wait_for(fn, timeout=5.0):
    end = time.time() + timeout
    while not (v := fn()) and time.time() < end:
        time.sleep(0.25)
    return v


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), "e0")


srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                        str(LOG), str(WEB)])
try:
    time.sleep(1)
    results = []
    for i in range(N):
        print(f"--- repeat {i + 1} of {N}; load {subprocess.run(['sysctl', '-n', 'vm.loadavg'], capture_output=True, text=True).stdout.strip()}")
        abx("open", BASE + "/index.html?tag=it")
        s = abx("snapshot").out
        for name, fld in [("Late icon", "latefield"), ("Late tab icon", "latefield2")]:
            r = abx("type", ref(s, "button", name), "late")
            typed = wait_for(lambda: field(fld) == "late")
            ks = keys_in(r)
            ok = r.code == 0 and typed and bool(ks) and all(k["el"] == fld for k in ks)
            print(f"{name}: {'PASS' if ok else 'FAIL'} {fld}={field(fld)!r} keys={[(k['ty'], k['key'], k['el']) for k in ks][:10]}")
        results.append(ok)  # the second one is check 113
        print(f"repeat {i + 1}: check 113 {'PASS' if ok else 'FAIL'}\n", flush=True)
    print(f"RESULT: {results.count(False)} of {N} failed")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
