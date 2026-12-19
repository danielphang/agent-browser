#!/usr/bin/env python3
"""#182 verifier r2 (V2 re-check, geometries the rf1 tests and v2.py do not use): strip.html's 700 px strip seen
through a frame narrower than it, as real `abx` commands in a throwaway Chrome (port 9335, scratch profile; probe
server on 8783 serving a copy of the worktree's stealth-check/www plus r2-verifier/pages).

  O  v2-offset.html: 300 px iframe offset 300 px from the page's left; Dec 25 (far right), then Dec 3 (now past the
     frame's LEFT edge: a leftward swipe), then Dec 12.
  N  v2-nested.html: a 450 px frame around a 600 px frame around the strip; Dec 6 (inside the inner frame, past the
     outer one), Dec 20, Dec 2.
  P  v2-pane.html: a 700 px frame inside a 350 px pane that scrolls only vertically; Dec 5, Dec 18, Dec 1.

Each sequence runs 3 times from a fresh page, the pointer persisting between commands as it does for an agent. After
each click: exit, the strip page's `picked N` and its own wheel dx/dy, and the outer page's wheel dx/dy (any wheel the
outer page gets means the pointer was beside the frame). Then the probe's scrollNoWheel for that frame.

    uv run --project abx python <this file> <abx project dir> <label>"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
ABX = Path(sys.argv[1]).resolve()
LABEL = sys.argv[2]
RUN = Path(tempfile.mkdtemp(prefix=f"abx-182v2r2-{LABEL}-"))
WWW, LOG, WEB = RUN / "www", RUN / "probe.jsonl", 8783
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="verify182r2")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[((?:f\d+)?e\d+)\]')
CASES = [("O", "v2-offset.html", "vo", ("Dec 25", "Dec 3", "Dec 12")),
         ("N", "v2-nested.html", "vm", ("Dec 6", "Dec 20", "Dec 2")),
         ("P", "v2-pane.html", "vp", ("Dec 5", "Dec 18", "Dec 1"))]


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=ROOT, timeout=300)
    return p, time.time() - t0


def probe(tag):
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == tag]
    x = (max(rows, key=lambda r: r["wall"]) if rows else {}).get("x", {})
    return f"probe[{tag}]: wheels={x.get('wheels')} scrolls={x.get('scrolls')} scrollNoWheel={x.get('scrollNoWheel')}"


def main():
    shutil.copytree(ROOT / "stealth-check/www", WWW)
    for f in (HERE / "pages").iterdir():
        shutil.copy(f, WWW)
    LOG.touch()
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
    tally = {}
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        print(f"label={LABEL} abx={ABX} sideways wheel in page.py: {'_wheel_across' in (ABX / 'abx/page.py').read_text()}")
        for case, url, tag, names in CASES:
            print(f"\n== {case}. {url}: {', '.join(names)}, x3 from a fresh page")
            for trial in range(3):
                abx("open", f"{BASE}/{url}")
                for name in names:
                    s = abx("snapshot")[0].stdout
                    ref = next((m[3] for m in map(REF.match, s.splitlines()) if m and m[1] == "button" and m[2] == name),
                               "e0")
                    p, dt = abx("click", ref)
                    t = abx("text")[0].stdout
                    got = [re.search(x, t) for x in (r"picked \S+", r"(?<!outer )wheel dx=-?\d+ dy=-?\d+",
                                                     r"outer wheel dx=-?\d+ dy=-?\d+")]
                    ok = p.returncode == 0 and got[0] is not None and got[0][0] == f"picked {name.split()[1]}"
                    tally.setdefault(f"{case} {name}", []).append(ok)
                    line1 = p.stdout.strip().splitlines()[0] if p.stdout.strip() else p.stderr.strip()[-200:]
                    print(f"  t{trial + 1} {name}: click {ref} exit={p.returncode} ({dt:.1f} s) {line1!r}\n    page: "
                          + "; ".join(m[0] for m in got if m), flush=True)
                print(f"  t{trial + 1} {probe(tag)}", flush=True)
        print("\ntally: " + "; ".join(f"{k} clicked {sum(v)}/{len(v)}" for k, v in tally.items()))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"run dir: {RUN}")


if __name__ == "__main__":
    main()
