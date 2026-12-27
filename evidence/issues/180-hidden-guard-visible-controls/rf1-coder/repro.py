#!/usr/bin/env python3
"""#180 rf1 coder reproduction of r1-verifier V1 and V2: real `abx` from the project given as argv[1] against a
throwaway Chrome on 9335 and the probe server on 8771, serving a temp copy of argv[2] (a stealth-check/www) plus
r1-verifier/verify180.html. Never 9222 or a real profile. Cut down from r1-verifier/repro.py.

    python3 repro.py <abx project dir> <www source dir> <set> > out.txt

set `verifier`: V1 (an opacity:0 checkbox over nothing with a shown <label for>) and V2's two redirected-node shapes
on verify180.html, plus checks.html's labelless opacity:0 trap. set `checks`: the same two V2 shapes as added to
checks.html by this fix wave.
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
PROJ, WWW, SET = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]
RUN = Path(tempfile.gettempdir()) / "abx-rf180" / time.strftime("run-%Y%m%d-%H%M%S")
LOG = RUN / "probe.jsonl"
BASE = "http://127.0.0.1:8771"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="it")
TARGETS = {
    "verifier": [
        ("checks.html", "checkbox", "Keep me posted", "hpcheck", "opacity:0 over nothing, no label: refused hidden"),
        ("verify180.html", "checkbox", "Remember me", "oplabel", "V1 opacity:0 over nothing, shown label: ?"),
        ("verify180.html", "link", "Free", "lnkhp", "V2 display:contents link, only box opacity:0: refused hidden"),
        ("verify180.html", "checkbox", "Covered toggle", "cov", "V2 sr-only checkbox, label under overlay: refused"),
    ],
    "checks": [
        ("checks.html", "checkbox", "Covered toggle", "cov", "V2 sr-only checkbox, label under overlay: refused"),
        ("checks.html", "link", "Free round", "lnkhp", "V2 display:contents link, only box opacity:0: refused"),
    ],
}[SET]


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
    shutil.copy(HERE.parent / "r1-verifier" / "verify180.html", www / "verify180.html")
    for d in ("profile", "home"):
        (RUN / d).mkdir(parents=True, exist_ok=True)
    LOG.touch()
    print(f"# abx project {PROJ}; www {WWW} (+ verify180.html); set {SET}; run dir {RUN}", flush=True)
    srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(www), str(LOG), "8771"])
    try:
        time.sleep(0.5)
        cur = None
        for pg, role, name, el, want in TARGETS:
            if pg != cur:
                abx("open", f"{BASE}/{pg}")
                cur = pg
            s = abx("snapshot").stdout
            line = next((ln.strip() for ln in s.splitlines() if ln.strip().startswith(f'- {role} "{name}"')), None)
            ref = re.search(r"\[(e\d+)\]", line or "")
            t0 = time.time() * 1000
            r = abx("click", ref.group(1) if ref else "e0")
            time.sleep(1.5)
            x = probe(pg)
            downs = [c["el"] for c in x["x"]["clicks"] if c["wall"] >= t0]
            changes = [(c["ty"], c["el"], c["trusted"]) for c in x["x"]["changes"] if c["wall"] >= t0]
            url = next((ln for ln in r.stdout.splitlines() if ln.startswith("url=")), None)
            print(f"RESULT click {pg} {el}: want={want!r} line={line!r} exit={r.returncode} "
                  f"out={(r.stdout + r.stderr).splitlines()[:2]} mousedowns={downs} changes={changes} "
                  f"value={x['fields'].get(el)!r} {url}\n", flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.kill()


main()
