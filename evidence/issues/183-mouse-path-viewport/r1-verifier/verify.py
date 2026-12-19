#!/usr/bin/env python3
"""#183 verifier r1: the same real-abx reproduction against main and the branch. Throwaway Chrome on 9335 (scratch
profile), probe server on 8783, page + probe from this worktree (stealth-check/www/topbar.html), abx from the project
dir given. Run from the worktree root:

    uv run --project abx python evidence/issues/183-mouse-path-viewport/r1-verifier/verify.py ABX_PROJECT_DIR

A  Done-when: ten clicks alternating between the two top-bar links (refs).
B  Done-when: `click 350,255` three times; mousemoves before each mousedown (2nd and 3rd start at rest).
C  Paths the tests miss: six `click x,y` alternating between two points 3 px in from one edge, for each of the four
   edges, then six along the anti-diagonal corner to corner, then six `hover` alternating on the two top-bar links.
For each: exit codes, the page's mousedowns (target, x, y), and every document/<html> mouseleave and mouseout to no
element the probe logged while that block ran.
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
PROJECT = Path(sys.argv[1]).resolve()
RUN = Path(tempfile.mkdtemp(prefix="abx-183v-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
WEB = 8783
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="verify183")
ENV.pop("VIRTUAL_ENV", None)
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[(e\d+)\]')
TOTAL = {"leaves": 0, "fails": 0}


def abx(*a, quiet=False):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(PROJECT), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=ROOT, timeout=120)
    if not quiet:
        print(f"$ abx {' '.join(a)}  exit={p.returncode} {p.stdout.splitlines()[0] if p.stdout else ''!r}"
              f"{' stderr=' + repr(p.stderr.strip()[-200:]) if p.stderr.strip() else ''}", flush=True)
    return p, t0, time.time()


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), "e0")


def probe(tag):
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == tag]
    return max(rows, key=lambda r: r["wall"])["x"] if rows else {}


def block(name, tag, cmds):
    print(f"\n== {name}")
    abx("open", f"{BASE}/topbar.html?tag={tag}")
    s, _, _ = abx("snapshot", quiet=True)
    links = {"HOME": ref(s.stdout, "link", "Home"), "ACCT": ref(s.stdout, "link", "Account")}
    runs = [abx(*[links.get(w, w) for w in c]) for c in cmds]
    x = probe(tag)
    t0, t1 = runs[0][1] * 1000, runs[-1][2] * 1000
    leaves = [e for e in x.get("leaves", []) if t0 <= e["wall"] <= t1]
    fails = sum(r[0].returncode != 0 for r in runs)
    TOTAL["leaves"] += len(leaves)
    TOTAL["fails"] += fails
    print(f"  exits={[r[0].returncode for r in runs]}")
    print(f"  mousedowns={[(c['el'], c['x'], c['y']) for c in x.get('clicks', [])]}")
    print(f"  moves before each mousedown={[c['moves'] for c in x.get('clicks', [])]}")
    print(f"  probe has leaves log: {'leaves' in x}; document leaves while this block ran: {len(leaves)} "
          f"(mouseleave {sum(e['ty'] == 'mouseleave' for e in leaves)}, mouseout to nothing "
          f"{sum(e['ty'] == 'mouseout' for e in leaves)}) at {[(e['ty'], e['x'], e['y']) for e in leaves]}")
    return x


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 9335)) == 0:
            sys.exit("port 9335 in use")
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"),
                            str(LOG), str(WEB)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/topbar.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        wt = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        print(f"abx project: {PROJECT}\nworktree HEAD (page + probe): {wt}")
        abx("open", f"{BASE}/topbar.html?tag=size")
        p, _, _ = abx("click", "99999,99999")
        m = re.search(r"\((\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)\)", p.stdout + p.stderr)
        W, H = (float(m[1]), float(m[2])) if m else (1280.0, 720.0)
        print(f"viewport from the refusal: {W:g}x{H:g}")

        block("A: ten clicks alternating between the two top-bar links", "alt",
              [("click", "HOME" if i % 2 == 0 else "ACCT") for i in range(10)])
        block("B: `click 350,255` three times on one point", "rest", [("click", "350,255")] * 3)
        pt = lambda x, y: f"{x:.0f},{y:.0f}"
        edges = {"top": ((0.05 * W, 3), (0.95 * W, 3)), "bottom": ((0.05 * W, H - 3), (0.95 * W, H - 3)),
                 "left": ((3, 0.08 * H), (3, 0.92 * H)), "right": ((W - 3, 0.08 * H), (W - 3, 0.92 * H)),
                 "anti-diagonal": ((3, H - 3), (W - 3, 3))}
        for name, (a, b) in edges.items():
            block(f"C: six clicks alternating 3 px in from the {name} edge", f"edge-{name}",
                  [("click", pt(*(a if i % 2 == 0 else b))) for i in range(6)])
        block("C: six hovers alternating between the two top-bar links", "hover",
              [("hover", "HOME" if i % 2 == 0 else "ACCT") for i in range(6)])
        print(f"\nTOTAL document leaves across all blocks: {TOTAL['leaves']}; non-zero exits: {TOTAL['fails']}")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"run dir: {RUN}")


if __name__ == "__main__":
    main()
