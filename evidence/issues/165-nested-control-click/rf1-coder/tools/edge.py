"""usage: edge.py <abx project> <www dir> <out file>: press `abx click x,y` at fractional y around the Red shoe card's
button top edge (y=203 in the throwaway window) and log which element the page saw the mousedown on, with clientY."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ABX, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
RUN = Path(tempfile.mkdtemp(prefix="e165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT="9343", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="e165")


def abx(*a):
    return subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                          timeout=120)


def clicks():
    best = {}
    for ln in LOG.read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if l.get("page", "").endswith("card.html") and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return [c for l in sorted(best.values(), key=lambda l: l["wall"]) for c in l["x"]["clicks"]]


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), "8793"])
out = OUT.open("w")
try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8793/card.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    abx("open", "http://127.0.0.1:8793/card.html?tag=e165")
    for y in [202.2, 202.4, 202.49, 202.51, 202.6, 202.74, 202.76, 202.9, 203.0, 203.2]:
        n = len(clicks())
        p = abx("click", f"176,{y}")
        time.sleep(0.6)
        new = clicks()[n:]
        line = f"press y={y}: exit={p.returncode} {p.stdout.splitlines()[:1]} mousedown={[(c['el'], c['x'], c['y']) for c in new]}"
        print(line, flush=True)
        out.write(line + "\n")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    out.close()
