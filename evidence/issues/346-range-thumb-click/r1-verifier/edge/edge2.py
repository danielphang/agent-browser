"""#346 verifier r1: click (and hover) each slider on www/edge2.html with a given abx, N fresh loads each, and print what
the agent sees: the click's exit and first line, and the slider's line in the snapshot before and after.

    uv run --project <abx project> python edge2.py <abx project> <stealth-check dir> <cdp port> <web port> <scratch> [N]
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PROJ, SC, CDP, WEB, SCR = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), Path(sys.argv[5])
N = int(sys.argv[6]) if len(sys.argv) > 6 else 5
WWW = Path(__file__).resolve().parent / "www"
for d in ("profile", "home"):
    (SCR / d).mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0",
           ABX_AGENT="edge2")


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
    for verb in ("click", "hover"):
        for name in ("Clipped", "Wide", "Ticks", "Framed"):
            for i in range(N):
                abx("open", f"http://127.0.0.1:{WEB}/edge2.html?tag={verb}{i}")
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
                print(f"{verb:5} {name:8} load {i}: before={before and before[0]!r} exit={code} line1={first!r} "
                      f"after={after!r}", flush=True)
    for (verb, name), (ok, kept, n) in tally.items():
        print(f"SUMMARY {verb} {name}: exit 0 in {ok} of {n}, value kept in {kept} of {n}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR / 'profile'}"], capture_output=True)
    srv.terminate()
