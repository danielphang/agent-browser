"""#165 review2: click each card on samename.html N times with one abx checkout; print what abx printed and what the
page logged (#hits and probe.js mousedowns).
usage: python -I samename.py <abx project dir> <www dir holding samename.html, next to server.py> <out file> [N]
Throwaway Chrome on CDP 9348, probe server on 8792, profile in a temp dir. Never 9222."""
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
N = int(sys.argv[4]) if len(sys.argv) > 4 else 10
PORT, WEB = 9348, 8792
RUN = Path(tempfile.mkdtemp(prefix="rv2-165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"),
           ABX_PACE="0", ABX_AGENT="rv2")
out = OUT.open("w")


def say(s):
    print(s, flush=True)
    out.write(s + "\n")


def abx(*a, quiet=False):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    if not quiet:
        say(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}".rstrip())
    return p


def downs():
    best = {}
    for ln in LOG.read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if l.get("page", "").endswith("samename.html") and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return [c["el"] for l in sorted(best.values(), key=lambda l: l["wall"]) for c in l["x"]["clicks"]]


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), str(WEB)])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{WEB}/samename.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    say(f"abx project: {ABX}  run dir: {RUN}  clicks per case: {N}")
    url = f"http://127.0.0.1:{WEB}/samename.html?tag=rv2"
    abx("open", url)
    snap = abx("snapshot").stdout
    links = re.findall(r'- link(?: "([^"]*)")?.*?\[(e\d+)\]', snap)
    say(f"links in snapshot: {links}")
    for i, (name, _) in enumerate(links):
        tally, hits = {}, []
        for _ in range(N):
            abx("open", url, quiet=True)
            ref = re.findall(r'- link(?: "([^"]*)")?.*?\[(e\d+)\]', abx("snapshot", quiet=True).stdout)[i][1]
            before = len(downs())
            p = abx("click", ref, quiet=True)
            time.sleep(0.6)
            t = abx("text", quiet=True).stdout
            u = next((l for l in p.stdout.splitlines() if l.startswith("url=")), None)
            k = (p.returncode, ((p.stdout + p.stderr).splitlines() or [""])[0], u, tuple(downs()[before:]),
                 next((l.strip() for l in t.splitlines() if "hits:" in l), "?"))
            tally[k] = tally.get(k, 0) + 1
        say(f"RESULT link {name!r}: click x{N} on a fresh page each: (exit, line1, url line, mousedowns, page hits) -> count")
        for k, v in tally.items():
            say(f"    {v}x {k}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    out.close()
