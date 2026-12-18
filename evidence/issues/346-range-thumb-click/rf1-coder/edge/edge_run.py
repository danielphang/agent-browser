"""#346 fix wave 1: `click` and `hover` named sliders on a local page with a given abx, N fresh loads each, and print
what the agent sees: the exit, the first output line, and the slider's snapshot line before and after.
Same loop as r1-verifier/edge/edge2.py, with the page, the verbs and the sliders as arguments.

    uv run --project <abx> python edge_run.py <abx> <stealth-check dir> <www dir> <page> <cdp> <web> <scratch> <N> \
        <verbs, comma-separated> <slider name>...
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PROJ, SC, WWW, PAGE = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
CDP, WEB, SCR, N, VERBS, NAMES = int(sys.argv[5]), int(sys.argv[6]), Path(sys.argv[7]), int(sys.argv[8]), \
    sys.argv[9].split(","), sys.argv[10:]
for d in ("profile", "home"):
    (SCR / d).mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0",
           ABX_AGENT="rf1edge")


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(PROJ), "abx", *a], env=ENV, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def line(out, name):
    m = re.search(rf'^\s*- slider "{name}"(.*?) \[((?:f\d+)?e\d+)\]', out, re.M)
    return m and (m[1].strip(), m[2])


srv = subprocess.Popen([sys.executable, str(SC / "server.py"), str(WWW), str(SCR / "probe.jsonl"), str(WEB)])
tally = {}
try:
    time.sleep(1)
    print(f"abx project: {PROJ}")
    for verb in VERBS:
        for name in NAMES:
            for i in range(N):
                abx("open", f"http://127.0.0.1:{WEB}/{PAGE}?tag={verb}{i}")
                _, s, _ = abx("snapshot")
                before = line(s, name)
                code, out, err = abx(verb, before[1] if before else "e0")
                _, a, _ = abx("snapshot")
                after = (line(a, name) or [None])[0]
                kept = before is not None and after is not None and after.split(" (")[0] == before[0].split(" (")[0]
                t = tally.setdefault((verb, name), [0, 0, 0])
                t[0] += code == 0
                t[1] += kept
                t[2] += 1
                first = (out.splitlines() or err.splitlines() or [""])[0]
                print(f"{verb:5} {name:10} load {i}: before={before and before[0]!r} exit={code} line1={first!r} "
                      f"after={after!r}", flush=True)
    for (verb, name), (ok, kept, n) in tally.items():
        print(f"SUMMARY {verb} {name}: exit 0 in {ok} of {n}, value kept in {kept} of {n}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR / 'profile'}"], capture_output=True)
    srv.terminate()
