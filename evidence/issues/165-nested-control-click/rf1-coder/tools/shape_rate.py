"""usage: shape_rate.py <abx project> <www dir> <out file> <n> <page> <role> <name>: click the element the snapshot lists
as `- <role> "<name>"` on <page> n times (a fresh snapshot before each, since a followed link makes refs stale) in a
throwaway Chrome (port 9343, server 8793); tally what abx printed and the element the page saw the mousedown on."""
import collections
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
PAGE, ROLE, NAME = sys.argv[5:8]
RUN = Path(tempfile.mkdtemp(prefix="m165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT="9343", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="m165")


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
        if l.get("page", "").endswith(PAGE) and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return [c["el"] for l in sorted(best.values(), key=lambda l: l["wall"]) for c in l["x"]["clicks"]]


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), "8793"])
out = OUT.open("w")
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:8793/{PAGE}", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    out.write(f"abx project: {ABX}  run dir: {RUN}  clicks: {N}\n")
    abx("open", f"http://127.0.0.1:8793/{PAGE}?tag=m165")
    out.write(abx("snapshot").stdout)
    printed = collections.Counter()
    for i in range(N):
        rf = re.search(rf'- {ROLE} "{re.escape(NAME)}"[^\[]*\[(e\d+)\]', abx("snapshot").stdout)
        p = abx("click", rf[1] if rf else "e0")
        line = ((p.stdout + p.stderr).splitlines() or [""])[0]
        printed[(p.returncode, line)] += 1
        out.write(f"click {i}: ref={rf[1] if rf else None} exit={p.returncode} {line!r}\n")
    time.sleep(1.5)
    got = downs()
    out.write(f"RESULT printed={dict(printed)} mousedowns={dict(collections.Counter(got))} (n={len(got)})\n")
    print(f"printed={dict(printed)} mousedowns={dict(collections.Counter(got))}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    out.close()
