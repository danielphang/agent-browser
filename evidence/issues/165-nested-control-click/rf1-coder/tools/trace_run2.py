"""usage: trace_run2.py <abx project> <www dir> <out dir> <n>: click the Red shoe card n times through trace2.py in a
throwaway Chrome (port 9343, server 8793); per click: exit, line, hit tests, press point, mousedowns the page logged."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ABX, WWW, OUT, N = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
OUT.mkdir(parents=True, exist_ok=True)
RUN = Path(tempfile.mkdtemp(prefix="t165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
TRACE = OUT / "trace.jsonl"
TRACE.write_text("")
ENV = dict(os.environ, ABX_PORT="9343", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="t165", TRACE=str(TRACE))
TOOL = Path(__file__).with_name("trace2.py")


def abx(*a):
    return subprocess.run(["uv", "run", "--project", str(ABX), "python", str(TOOL), *a], env=ENV, capture_output=True,
                          text=True, timeout=120)


def downs():
    best = {}
    for ln in LOG.read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if l.get("page", "").endswith("card.html") and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return [c["el"] for l in sorted(best.values(), key=lambda l: l["wall"]) for c in l["x"]["clicks"]]


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), "8793"])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8793/card.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    abx("open", "http://127.0.0.1:8793/card.html?tag=t165")
    card = re.search(r'- link "Red shoe" \[(e\d+)\]', abx("snapshot").stdout)[1]
    out = []
    for i in range(N):
        before_t, before_d = sum(1 for _ in TRACE.open()), len(downs())
        p = abx("click", card)
        time.sleep(0.8)
        ev = [json.loads(l) for l in TRACE.read_text().splitlines()[before_t:]]
        out.append({"i": i, "exit": p.returncode, "line1": (p.stdout + p.stderr).splitlines()[:1], "events": ev,
                    "downs": downs()[before_d:]})
        pr = [e for e in ev if e["kind"] == "press"]
        box = ev[0]["box"] if ev else None
        print(i, p.returncode, out[-1]["line1"], "hits", sum(e["kind"] == "hit" for e in ev),
              "press", [(round(e["x"], 3), round(e["y"], 3), "rel_y", round(e["y"] - box[1], 3)) for e in pr],
              "downs", out[-1]["downs"], flush=True)
    (OUT / "clicks.json").write_text(json.dumps(out, indent=1))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
