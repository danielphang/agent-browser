"""#165 rf2 coder. usage: edges.py <abx project> <www dir with edges.html> <out file> [ABX_PORT for a Chrome you started]
Presses `abx click x,y` across each edge of the two buttons on edges.html (left, right at the button's middle row; top,
bottom at its middle column), from 0.7 px before the edge to 0.2 px after it, and logs which element the page saw the
mousedown on. Models, for a button spanning [L, R) x [T, B) and device pixel ratio d:
  box   : the press meets the device pixel that starts at the point: hits the button iff x in (L - 1/d, R), y in (T - 1/d, B)
  plus  : the press hits the point + 1/2 px: x in (L - .5, R - .5], y in (T - .5, B - .5]
  exact : the point itself: x in [L, R), y in [T, B)
Throwaway Chrome on 9347 (or the given port), server 8797, profile in a temp dir."""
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
RUN = Path(tempfile.mkdtemp(prefix="edges165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT="9347", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="edges165")
if len(sys.argv) > 4:  # a Chrome started by hand on that port (e.g. --force-device-scale-factor=1)
    ENV = dict(os.environ, ABX_PORT=sys.argv[4], ABX_HOME=str(RUN / "home"), ABX_PACE="0", ABX_AGENT="edges165")


def abx(*a):
    return subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                          timeout=120)


def downs():
    best = {}
    for ln in LOG.read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if l.get("page", "").endswith("edges.html") and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return [c["el"] for l in sorted(best.values(), key=lambda l: l["wall"]) for c in l["x"]["clicks"]]


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), "8797"])
out = OUT.open("w")


def say(s):
    print(s, flush=True)
    out.write(s + "\n")


try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8797/edges.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    abx("open", "http://127.0.0.1:8797/edges.html?tag=edges")
    time.sleep(0.5)
    rect = next(l for l in abx("text").stdout.splitlines() if "RECT" in l)
    say(rect)
    d = float(re.search(r"dpr=([\d.]+)", rect)[1])
    for bid in ("hb", "wb"):
        L, T, R, B = (float(re.search(rf"RECT {bid} left=([\d.]+) top=([\d.]+) right=([\d.]+) bottom=([\d.]+)", rect)[i])
                      for i in (1, 2, 3, 4))
        cx, cy = round((L + R) / 2 + 0.13, 2), round((T + B) / 2 + 0.13, 2)
        for edge, at in (("left", L), ("right", R), ("top", T), ("bottom", B)):
            for off in (-0.7, -0.6, -0.5, -0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2):
                v = round(at + off, 3)
                x, y = (v, cy) if edge in ("left", "right") else (cx, v)
                n = len(downs())
                p = abx("click", f"{x},{y}")
                time.sleep(0.5)
                new = downs()[n:]
                axis, lo, hi = (x, L, R) if edge in ("left", "right") else (y, T, B)
                model = {"box": lo - 1 / d < axis < hi, "plus": lo - .5 < axis <= hi - .5, "exact": lo <= axis < hi}
                on = new == [bid]
                say(f"{bid} {edge:6} edge={at:<7} press=({x}, {y}) {edge}{off:+.1f}: exit={p.returncode} mousedown={new} "
                    f"-> {'button' if on else 'tile'}; predicted button by "
                    + " ".join(f"{k}={'Y' if m else 'n'}{'' if m == on else '(WRONG)'}" for k, m in model.items()))
finally:
    if len(sys.argv) <= 4:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    out.close()
