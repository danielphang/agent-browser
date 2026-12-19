#!/usr/bin/env python3
"""#182 coder rf1 (V1): click `Slide 2` and `Slide 3` on pages/snap-log.html from a fresh page each time, in a
throwaway Chrome (port 9335, scratch profile; probe server on 8783 serving a copy of stealth-check/www plus
rf1-coder/pages), and print each command's exit and the page's own wheel/scroll/scrollend log, so a refusal can be
matched against the strip's scrollLeft when abx re-measured.

    uv run --project abx python <this file> <abx project dir> <label> [rounds]"""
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
ROUNDS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
RUN = Path(tempfile.mkdtemp(prefix=f"abx-182c-{LABEL}-"))
WWW = RUN / "www"
LOG = RUN / "probe.jsonl"
LOG.touch()
WEB = 8783
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="coder182")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[((?:f\d+)?e\d+)\]')


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=ROOT, timeout=300)
    return p, time.time() - t0


def main():
    shutil.copytree(ROOT / "stealth-check/www", WWW)
    for f in (HERE / "pages").iterdir():
        shutil.copy(f, WWW)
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
        for name in ("Slide 2", "Slide 3", "Slide 5") * ROUNDS:
            abx("open", BASE + "/snap-log.html")
            s = abx("snapshot")[0].stdout
            ref = next((m[3] for m in map(REF.match, s.splitlines()) if m and m[1] == "button" and m[2] == name), "e0")
            p, dt = abx("click", ref)
            t = abx("text")[0].stdout
            picked = re.search(r"picked \S+", t)
            log = re.search(r"log (.*)", t)
            ok = p.returncode == 0 and picked and picked[0] == f"picked s{name[-1]}"
            tally.setdefault(name, []).append(bool(ok))
            print(f"{name}: exit={p.returncode} ({dt:.1f} s) {p.stdout.strip().splitlines()[0] if p.stdout.strip() else ''!r}"
                  f" {picked[0] if picked else ''}\n  {log[1] if log else ''}", flush=True)
        print("\ntally: " + "; ".join(f"{k} clicked {sum(v)}/{len(v)}" for k, v in tally.items()))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"run dir: {RUN}")


if __name__ == "__main__":
    main()
