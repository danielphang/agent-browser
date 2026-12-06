"""usage: trace_run.py <abx project> <www dir> <out dir> <n>: open card.html in a throwaway Chrome (port 9343, server
8793), click the Red shoe card n times through trace.py, then summarise refusals with their traced hit tests."""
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
TOOL = Path(__file__).with_name("trace.py")


def abx(*a):
    return subprocess.run(["uv", "run", "--project", str(ABX), "python", str(TOOL), *a], env=ENV, capture_output=True,
                          text=True, timeout=120)


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), "8793"])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8793/card.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    abx("open", "http://127.0.0.1:8793/card.html?tag=t165")
    snap = abx("snapshot").stdout
    card = re.search(r'- link "Red shoe" \[(e\d+)\]', snap)[1]
    out = []
    for i in range(N):
        before = sum(1 for _ in TRACE.open())
        p = abx("click", card)
        lines = [json.loads(l) for l in TRACE.read_text().splitlines()[before:]]
        out.append({"i": i, "exit": p.returncode, "line1": (p.stdout + p.stderr).splitlines()[:1], "hits": lines})
    (OUT / "clicks.json").write_text(json.dumps(out, indent=1))
    for c in out:
        rel = [(round((h["x"] - h["box"][0]) / h["box"][2], 2), round((h["y"] - h["box"][1]) / h["box"][3], 2),
                h["r"][:40], h["vp"]) for h in c["hits"]]
        print(c["i"], c["exit"], c["line1"], len(c["hits"]), rel if c["exit"] else rel[-1:])
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
