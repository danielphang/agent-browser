"""#165 r2 verifier (edge2.py on r2hunt.html's 11 px mini tile, whose top edge is fractional). usage: edge3.py <abx project> <www dir with mini-rect.html> <out file>
Reads the Add to cart button's measured top edge T from the page itself (getBoundingClientRect, printed in #rect), then
presses `abx click 176,<y>` at y = T-0.6, T-0.51, T-0.49, T-0.3, T-0.01, T+0.2 and logs which element the page saw the
mousedown on. Models: Chrome hit-tests the nearest whole pixel -> T-0.49 and above land on the button; the exact float
point -> everything below T lands on the card; floor (int) -> only T and above land on the button.
Throwaway Chrome on 9343, server 8793."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ABX, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
RUN = Path(tempfile.mkdtemp(prefix="e2v165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT="9343", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="e2v165")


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
        if l.get("page", "").endswith("mini-rect.html") and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return [c for l in sorted(best.values(), key=lambda l: l["wall"]) for c in l["x"]["clicks"]]


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), "8793"])
out = OUT.open("w")
try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8793/mini-rect.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    abx("open", "http://127.0.0.1:8793/mini-rect.html?tag=e2")
    time.sleep(0.5)
    rect = next(l for l in abx("text").stdout.splitlines() if "RECT" in l)
    out.write(rect + "\n")
    T = float(re.search(r"cart top=([\d.]+)", rect)[1])
    X = round((float(re.search(r"left=([\d.]+)", rect)[1]) + float(re.search(r"right=([\d.]+)", rect)[1])) / 2, 2)
    for d in [-0.7, -0.6, -0.5, -0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:
        y = round(T + d, 3)
        n = len(clicks())
        p = abx("click", f"{X},{y}")
        time.sleep(0.6)
        new = clicks()[n:]
        line = f"press y={y} (T{d:+}): exit={p.returncode} {(p.stdout + p.stderr).splitlines()[:1]} mousedown={[(c['el'], c['x'], c['y']) for c in new]}"
        print(line, flush=True)
        out.write(line + "\n")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    out.close()
