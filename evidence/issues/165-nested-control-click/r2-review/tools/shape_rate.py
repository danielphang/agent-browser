"""#165 r2 verifier. usage: shape_rate.py <abx project> <www dir> <out file> <page> <n> <role|name|cmd>...
For each shape: n times, open the page fresh, read the ref from a snapshot, run `abx <cmd> <ref>`, then record what abx
printed, the url line, the mousedowns the page logged (probe.js) and the page's own #hits line. Throwaway Chrome on
port 9347 (never 9222/9335), local server 8797, profile in a temp dir."""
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

ABX, WWW, OUT, PAGE, N = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], int(sys.argv[5])
SHAPES = [s.split("|") for s in sys.argv[6:]]
RUN = Path(tempfile.mkdtemp(prefix="r2rev165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT="9348", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="r2v165")
URL = f"http://127.0.0.1:8798/{PAGE}?tag=r2v"
out = OUT.open("w")


def say(s):
    print(s, flush=True)
    out.write(s + "\n")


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


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), "8798"])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(URL, timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    say(f"abx project: {ABX}  run dir: {RUN}  page: {PAGE}  n per shape: {N}")
    for role, name, cmd in SHAPES:
        tally = collections.Counter()
        for i in range(N):
            abx("open", URL)
            m = re.search(r'- %s "%s"[^\[]*\[(e\d+)\]' % (re.escape(role), re.escape(name)), abx("snapshot").stdout)
            before = len(downs())
            p = abx(cmd, m[1] if m else "e0")
            time.sleep(0.6)
            text = abx("text").stdout
            line1 = ((p.stdout + p.stderr).splitlines() or [""])[0]
            url = next((l for l in p.stdout.splitlines() if l.startswith("url=")), None)
            frag = url.split()[0].split("#")[1] if url and "#" in url.split()[0] else ""
            hits = next((l.strip() for l in text.splitlines() if "hits:" in l), "?")
            key = (p.returncode, line1, "#" + frag, tuple(downs()[before:]), hits)
            tally[key] += 1
            out.write(f"  {role} {name!r} {cmd} #{i}: ref={m[1] if m else None} {key}\n")
        say(f"RESULT {role} \"{name}\" {cmd} x{N} on a fresh page each: (exit, line1, url fragment, mousedowns, page hits) -> count")
        for k, v in tally.most_common():
            say(f"    {v}x {k}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    out.close()
