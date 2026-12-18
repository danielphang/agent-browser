"""Click each slider on edge/www/edge.html with a given abx, 3 fresh loads each, and print what the agent sees.

    uv run --project <abx project> python edge.py <abx project> <worktree> <cdp port> <web port> <scratch dir>

Per click: the click's exit and first line, and the slider's line in the snapshot before and after."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PROJ, WT, CDP, WEB, SCR = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), Path(sys.argv[5])
WWW = Path(__file__).resolve().parent / "www"
for d in ("profile", "home"):
    (SCR / d).mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0",
           ABX_AGENT="edge")


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(PROJ), "abx", *a], env=ENV, capture_output=True, text=True)
    return p.returncode, p.stdout


def line(out, name):
    m = re.search(rf'^\s*- slider "{name}"(.*?) \[(e\d+)\]', out, re.M)
    return m and (m[1].strip(), m[2])


srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(WWW), str(SCR / "probe.jsonl"), str(WEB)])
try:
    time.sleep(1)
    print(f"abx project: {PROJ}")
    for name in ("No thumb", "Zero thumb", "RTL", "From price", "To price"):
        for i in range(3):
            abx("open", f"http://127.0.0.1:{WEB}/edge.html?tag=edge{i}")
            _, s = abx("snapshot")
            before = line(s, name)
            code, out = abx("click", before[1] if before else "e0")
            _, a = abx("snapshot")
            print(f"{name:11} load {i}: before={before and before[0]!r} click exit={code} "
                  f"line1={out.splitlines()[0] if out else ''!r} after={(line(a, name) or [None])[0]!r}", flush=True)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR / 'profile'}"], capture_output=True)
    srv.terminate()
