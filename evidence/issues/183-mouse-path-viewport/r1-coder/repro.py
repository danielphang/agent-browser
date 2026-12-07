#!/usr/bin/env python3
"""#183 reproduction: real `abx` commands on stealth-check/www/topbar.html in a throwaway Chrome (port 9335, scratch
profile, probe server on 8783), abx run from the project dir given (default: this worktree's abx). The page and its
probe come from this worktree in both runs, so only abx differs. Run from the worktree root:

    uv run --project abx python evidence/issues/183-mouse-path-viewport/r1-coder/repro.py [ABX_PROJECT_DIR]

A: ten clicks alternating between the two top-bar links (12-32 px below the top edge): the page's mousedowns, and
   every document/<html> mouseleave and mouseout to no element it logged while they ran.
B: `click 350,255` three times on the same point: the mousemoves the page saw before each mousedown. The 2nd and 3rd
   start where the pointer already rests.
"""
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
PROJECT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "abx"
RUN = Path(tempfile.mkdtemp(prefix="abx-183-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
WEB = 8783
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="repro183")
ENV.pop("VIRTUAL_ENV", None)
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[(e\d+)\]')


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(PROJECT), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=ROOT, timeout=120)
    print(f"$ abx {' '.join(a)}\n  exit={p.returncode} line1={p.stdout.splitlines()[0] if p.stdout else ''!r}"
          f"{' stderr=' + repr(p.stderr.strip()[-200:]) if p.stderr.strip() else ''}", flush=True)
    return p, t0, time.time()


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), "e0")


def probe(tag):
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == tag]
    return max(rows, key=lambda r: r["wall"])["x"] if rows else {}


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 9335)) == 0:
            sys.exit("port 9335 in use")
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"),
                            str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/topbar.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        head = subprocess.run(["git", "-C", str(PROJECT), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True).stdout.strip() or "(not a git checkout)"
        print(f"abx project: {PROJECT} (git HEAD {head})\nworktree HEAD (page + probe): "
              f"{subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()}")

        print("\n== A: ten clicks alternating between two top-bar links")
        abx("open", BASE + "/topbar.html?tag=alt")
        s, _, _ = abx("snapshot")
        links = [ref(s.stdout, "link", "Home"), ref(s.stdout, "link", "Account")]
        runs = [abx("click", links[i % 2]) for i in range(10)]
        x = probe("alt")
        t0, t1 = runs[0][1] * 1000, runs[-1][2] * 1000
        leaves = [e for e in x.get("leaves", []) if t0 <= e["wall"] <= t1]
        print(f"  mousedowns={[c['el'] for c in x.get('clicks', [])]}")
        print(f"  moves before each mousedown={[c['moves'] for c in x.get('clicks', [])]}")
        print(f"  document leaves while clicking: {len(leaves)} "
              f"(mouseleave {sum(e['ty'] == 'mouseleave' for e in leaves)}, "
              f"mouseout to nothing {sum(e['ty'] == 'mouseout' for e in leaves)}) at "
              f"{[(e['ty'], e['x'], e['y']) for e in leaves]}")

        print("\n== B: `click 350,255` three times on one point")
        abx("open", BASE + "/topbar.html?tag=rest")
        for _ in range(3):
            abx("click", "350,255")
        x = probe("rest")
        print(f"  mousedowns={[(c['el'], c['x'], c['y']) for c in x.get('clicks', [])]}")
        print(f"  moves before each mousedown={[c['moves'] for c in x.get('clicks', [])]} "
              f"(DOM events, coalesced excluded: {[c['movesEv'] for c in x.get('clicks', [])]})")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"\nrun dir: {RUN}")


if __name__ == "__main__":
    main()
