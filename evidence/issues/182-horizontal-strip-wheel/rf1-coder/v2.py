#!/usr/bin/env python3
"""#182 coder rf1 (V2): `Dec 5` (inside the strip's box, past the frame's right edge), `Dec 12` and `Dec 20` (past
the strip's right edge) in strip.html's 700 px strip inside a 400 px iframe (pages/strip-frame-narrow-log.html), each
clicked three times from a fresh page in one throwaway Chrome (port 9335; the pointer persists between commands as it
does for an agent). Prints each click's exit, the frame's `picked N` and wheel count, the outer page's own wheel count,
and what the frame's probe saw. Probe server on 8783 serves a copy of stealth-check/www plus rf1-coder/pages.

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
RUN = Path(tempfile.mkdtemp(prefix=f"abx-182v2-{LABEL}-"))
WWW, LOG, WEB = RUN / "www", RUN / "probe.jsonl", 8783
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="coder182")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[((?:f\d+)?e\d+)\]')


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=ROOT, timeout=300)
    return p, time.time() - t0


def probe():
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == "vn"]
    x = (max(rows, key=lambda r: r["wall"]) if rows else {}).get("x", {})
    return (f"frame probe: wheels={x.get('wheels')} scrolls={x.get('scrolls')} scrollNoWheel={x.get('scrollNoWheel')} "
            f"mousedowns={[c['el'] for c in x.get('clicks', [])]}")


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
        print(f"label={LABEL} abx={ABX}")
        for name in ("Dec 5", "Dec 12", "Dec 20") * 3:
            abx("open", BASE + "/strip-frame-narrow-log.html")
            s = abx("snapshot")[0].stdout
            ref = next((m[3] for m in map(REF.match, s.splitlines()) if m and m[1] == "button" and m[2] == name), "e0")
            p, dt = abx("click", ref)
            t = abx("text")[0].stdout
            got = [re.search(x, t) for x in (r"picked \S+", r"(?<!outer )wheel dx=-?\d+ dy=-?\d+", r"outer wheel dx=-?\d+ dy=-?\d+")]
            ok = p.returncode == 0 and got[0] is not None and got[0][0] == f"picked {name.split()[1]}"
            tally.setdefault(name, []).append(ok)
            line1 = p.stdout.strip().splitlines()[0] if p.stdout.strip() else ""
            print(f"{name}: click {ref} exit={p.returncode} ({dt:.1f} s) {line1!r}\n  page: "
                  + "; ".join(m[0] for m in got if m) + f"\n  {probe()}", flush=True)
        print("\ntally: " + "; ".join(f"{k} clicked {sum(v)}/{len(v)}" for k, v in tally.items()))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"run dir: {RUN}")


if __name__ == "__main__":
    main()
