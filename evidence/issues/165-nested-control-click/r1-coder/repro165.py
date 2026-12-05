"""#165 reproduction: N clicks on a card ref whose own button fills half of it; which element each press reached.
usage: python repro165.py <abx project dir> <www dir> <out file> [clicks]
Throwaway Chrome on port 9341 (never 9222/9333/9334/9335), local server on 8791, profile in a temp dir."""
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
N = int(sys.argv[4]) if len(sys.argv) > 4 else 8
PORT, WEB = 9341, 8791
RUN = Path(tempfile.mkdtemp(prefix="repro165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"),
           ABX_PACE="0", ABX_AGENT="repro165")
SERVER = WWW.parent / "server.py"
out = OUT.open("w")


def say(s):
    print(s, flush=True)
    out.write(s + "\n")


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    say(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}".rstrip())
    return p


def mousedowns():
    best = {}
    for ln in LOG.read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if l.get("page", "").endswith("card.html") and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return [c["el"] for l in sorted(best.values(), key=lambda l: l["wall"]) for c in l["x"]["clicks"]]


srv = subprocess.Popen([sys.executable, str(SERVER), str(WWW), str(LOG), str(WEB)])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{WEB}/card.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    say(f"abx project: {ABX}  git: " + subprocess.run(["git", "-C", str(ABX), "rev-parse", "--short", "HEAD"],
                                                     capture_output=True, text=True).stdout.strip())
    abx("open", f"http://127.0.0.1:{WEB}/card.html?tag=repro")
    s = abx("snapshot")
    ref = lambda role, name: (re.search(rf'- {role} "{re.escape(name)}".*\[(e\d+)\]', s.stdout) or [None, "e0"])[1]
    card, cart, full, item = ref("link", "Red shoe"), ref("button", "Add to cart"), ref("link", "Blue shoe"), ref("menuitem", "Products")
    results = [abx("click", card).stdout.splitlines()[:1] for _ in range(N)]
    time.sleep(1.5)
    downs = mousedowns()
    say(f"\nRESULT card ref {card} x{N}: printed={[r[0] if r else '' for r in results]}")
    say(f"RESULT mousedowns on the page: {downs}")
    say(f"RESULT presses on the card's own button: {downs.count('cart')} of {len(downs)}")
    t = abx("text")
    say("RESULT page hits line: " + next((l for l in t.stdout.splitlines() if l.startswith("hits:")), "?"))
    before = len(downs)
    f = abx("click", full)
    time.sleep(1.5)
    say(f"RESULT filled card {full}: line1={f.stdout.splitlines()[:1]} exit={f.returncode} "
        f"new mousedowns={mousedowns()[before:]}")
    before = len(mousedowns())
    c = abx("click", cart)
    time.sleep(1.5)
    say(f"RESULT inner button by its own ref {cart}: line1={c.stdout.splitlines()[:1]} exit={c.returncode} "
        f"new mousedowns={mousedowns()[before:]}")
    before = len(mousedowns())
    m = abx("click", item)
    time.sleep(1.5)
    say(f"RESULT menu item wrapping its link {item}: line1={m.stdout.splitlines()[:1]} exit={m.returncode} "
        f"new mousedowns={mousedowns()[before:]} url={[l for l in m.stdout.splitlines() if l.startswith('url=')]}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    say(f"run dir: {RUN}")
    out.close()
