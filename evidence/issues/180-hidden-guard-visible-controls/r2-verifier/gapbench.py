#!/usr/bin/env python3
"""#209 A/B: does the branch's abx end `type` sooner after its last keyup than main's? Interleaves main's and the
branch's abx on one throwaway Chrome (9335) and one probe server (8771, the branch's stealth-check/www), N rounds.
Each round, per side: snapshot, then `abx type <Late icon> late` (the t_abx check-112 command). tail = abx process
exit (wall) - the last keyup the page logged into latefield during it. t_abx's next check starts right after that
exit; a tail plus harness time under 300 ms is #209's FAIL.

    python3 gapbench.py <main abx project> <branch abx project> <www dir> <N>
"""
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MAIN, BRANCH, WWW, N = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), int(sys.argv[4])
RUN = Path(tempfile.gettempdir()) / "abx-v180r2-gap" / time.strftime("run-%Y%m%d-%H%M%S")
LOG = RUN / "probe.jsonl"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="it")


def abx(proj, *a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(proj), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    t1 = time.time()
    print(f"$ [{proj.parent.name}] abx {' '.join(a)}  [exit {p.returncode}] [t0={t0:.3f} t1={t1:.3f}]\n"
          f"{p.stdout.strip()[:300]}{p.stderr.strip()[:300]}", flush=True)
    return p, t0 * 1000, t1 * 1000


def keyups(field, t0):
    out = []
    for ln in LOG.read_text().splitlines():
        if ln.startswith("{"):
            for k in json.loads(ln).get("x", {}).get("keys", []):
                if k.get("el") == field and k.get("ty") == "u" and k["wall"] >= t0:
                    out.append(k["wall"])
    return out


def main():
    www = RUN / "www"
    shutil.copytree(WWW, www)
    for d in ("profile", "home"):
        (RUN / d).mkdir(parents=True, exist_ok=True)
    LOG.touch()
    srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(www), str(LOG), "8771"])
    tails = {"main": [], "branch": []}
    try:
        time.sleep(0.5)
        abx(BRANCH, "open", "http://127.0.0.1:8771/index.html?tag=it")
        for i in range(N):
            for side, proj in (("main", MAIN), ("branch", BRANCH)) if i % 2 == 0 else (("branch", BRANCH), ("main", MAIN)):
                s, _, _ = abx(proj, "snapshot")
                ref = re.search(r'- button "Late icon" \[(e\d+)\]', s.stdout)
                p, t0, t1 = abx(proj, "type", ref.group(1) if ref else "e0", "late")
                time.sleep(1.5)
                ups = keyups("latefield", t0)
                tail = t1 - max(ups) if ups and p.returncode == 0 else None
                tails[side].append(tail)
                print(f"ROUND {i} {side}: exit={p.returncode} keyups={len(ups)} tail_ms={tail}\n", flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.kill()
    for side, v in tails.items():
        ok = [x for x in v if x is not None]
        print(f"SUMMARY {side}: n={len(ok)}/{len(v)} tail_ms min={min(ok):.0f} median={statistics.median(ok):.0f} "
              f"max={max(ok):.0f} all={[round(x) for x in ok]}")


main()
