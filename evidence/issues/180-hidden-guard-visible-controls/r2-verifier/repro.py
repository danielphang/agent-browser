#!/usr/bin/env python3
"""#180 r2 verifier reproduction (r1-verifier/repro.py plus the two checks.html fixtures the rf1 fix wave added): real `abx` (from the project given as argv[1]: the branch worktree's abx/ or main's)
against a throwaway Chrome on 9335 and the probe server on 8771 serving a temp copy of the branch's stealth-check/www
plus verify180.html (this folder). Never 9222 or a real profile. For each target: snapshot line, the abx result, the
mousedowns and change events the page logged during it, the field value, and the URL after it.

    python3 repro.py <abx project dir> <www source dir> > out.txt
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ, WWW = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
RUN = Path(tempfile.gettempdir()) / "abx-v180r2" / time.strftime("run-%Y%m%d-%H%M%S")
LOG = RUN / "probe.jsonl"
BASE = "http://127.0.0.1:8771"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="it")
# (page, verb, role, name prefix, element id the probe reports, expectation on the branch)
TARGETS = [
    ("checks.html", "hover", "checkbox", "Dark mode", "dark", "hover reaches the label, no mousedown, no change"),
    ("checks.html", "click", "checkbox", "Twilight rate", "twilight", "pressed itself, change"),
    ("checks.html", "click", "checkbox", "Select row 3", "row3", "pressed itself, change"),
    ("checks.html", "click", "checkbox", "Dark mode", "dark", "clicked its label, change"),
    ("checks.html", "click", "radio", "2 players", "p2", "clicked its label, change"),
    ("checks.html", "click", "link", "Course photo", "lnkimg", "followed #img"),
    ("checks.html", "click", "link", "Book tee times", "lnkabs", "followed #abs"),
    ("checks.html", "click", "link", "Tee sheet", "lnkcontents", "followed #contents"),
    ("checks.html", "click", "link", "Pebble Beach", "lnkblock", "followed #block"),
    ("checks.html", "click", "checkbox", "Keep me posted", "hpcheck", "refused hidden"),
    ("checks.html", "click", "checkbox", "I agree to the terms", "terms", "refused hidden"),
    ("checks.html", "click", "checkbox", "Covered toggle", "cov", "rf1 V2 fixture: refused covered, no press"),
    ("checks.html", "click", "link", "Free round", "lnkhp", "rf1 V2 fixture: refused hidden, not followed"),
    ("verify180.html", "click", "link", "Plain text link", "lnktext", "V1 followed #text"),
    ("verify180.html", "click", "checkbox", "Share my data", "optrap", "V2 D9 cost: pressed (documented)"),
    ("verify180.html", "click", "checkbox", "Remember me", "oplabel", "V3 label route for an opacity:0 box"),
    ("verify180.html", "click", "checkbox", "Locked option", "dis", "V4 disabled: what does abx say?"),
    ("verify180.html", "click", "checkbox", "Plain box", "plain", "V5 pressed itself, no label line"),
    ("verify180.html", "click", "radio", "Plain radio", "plainr", "V5 pressed itself, no label line"),
    ("verify180.html", "click", "link", "Cheap tee times", "lnkseo", "V6 first box off-screen"),
    ("verify180.html", "click", "link", "Free", "lnkhp", "V7 trap link stays refused"),
    ("verify180.html", "click", "checkbox", "Covered toggle", "cov", "V8 refused covered, no press"),
]


def abx(*a):
    t = time.time()
    p = subprocess.run(["uv", "run", "--project", str(PROJ), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    print(f"$ abx {' '.join(a)}   ({time.time() - t:.1f}s)\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def probe(pg):
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.startswith("{")]
    rows = [r for r in rows if r.get("page", "").split("#")[0].endswith(pg)]
    return max(rows, key=lambda r: r["wall"]) if rows else {"x": {"clicks": [], "changes": []}, "fields": {}}


def main():
    www = RUN / "www"
    shutil.copytree(WWW, www)
    shutil.copy(HERE / "verify180.html", www / "verify180.html")
    for d in ("profile", "home"):
        (RUN / d).mkdir(parents=True, exist_ok=True)
    LOG.touch()
    print(f"# abx project {PROJ}; www {WWW} (+ verify180.html); run dir {RUN}", flush=True)
    srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(www), str(LOG), "8771"])
    try:
        time.sleep(0.5)
        cur = None
        for pg, verb, role, name, el, want in TARGETS:
            if pg != cur:
                abx("open", f"{BASE}/{pg}")
                cur = pg
            s = abx("snapshot").stdout  # anew each time: a followed link changes the URL, which makes old refs stale
            line = next((ln.strip() for ln in s.splitlines() if ln.strip().startswith(f'- {role} "{name}')), None)
            ref = re.search(r"\[(e\d+)\]", line or "")
            t0 = time.time() * 1000
            r = abx(verb, ref.group(1) if ref else "e0")
            time.sleep(1.5)
            x = probe(pg)
            downs = [c["el"] for c in x["x"]["clicks"] if c["wall"] >= t0]
            changes = [(c["ty"], c["el"], c["trusted"]) for c in x["x"]["changes"] if c["wall"] >= t0]
            url = next((ln for ln in r.stdout.splitlines() if ln.startswith("url=")), None)
            print(f"RESULT {verb} {el}: want={want!r} line={line!r} exit={r.returncode} "
                  f"out={(r.stdout + r.stderr).splitlines()[:2]} mousedowns={downs} changes={changes} "
                  f"value={x['fields'].get(el)!r} {url}\n", flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.kill()


main()
