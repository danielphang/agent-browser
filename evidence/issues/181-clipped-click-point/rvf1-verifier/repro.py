#!/usr/bin/env python3
"""rvf1 verifier, #181 (copy of rvf1-coder/repro.py: ports 9353/8819, pages from rvf1-verifier, rvf1-coder and r1-review): real `abx` commands in a throwaway Chrome (port 9353,
scratch profile, probe server on 8819) on a page served from a scratch copy of stealth-check/www plus pages/. Each
target is clicked N times, each from a fresh `open`. Prints exit code + first line per try, the probe's mousedowns that
landed on the target (mousedown and click both on it) and the page's wheel count. `--text` prints `abx text` after one
open instead. Usage, from the worktree root:

    uv run --project abx python <this> <abx project dir> <page> [--tries N] [--text] [id:role:name ...]
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path.cwd()
PROJ = Path(sys.argv[1]).resolve()
PAGE = sys.argv[2]
ARGS = sys.argv[3:]
TRIES = int(ARGS[ARGS.index("--tries") + 1]) if "--tries" in ARGS else 3
TARGETS = [a.split(":", 2) for a in ARGS if a.count(":") >= 2]
HERE = Path(__file__).resolve().parent
RUN = Path(tempfile.mkdtemp(prefix="abx-181rvf1v-"))
WWW = RUN / "www"
shutil.copytree(ROOT / "stealth-check/www", WWW)
for p in [q for d in ("pages", "../rvf1-coder/pages", "../r1-review/pages") for q in (HERE / d).iterdir()]:
    shutil.copy(p, WWW / p.name)
LOG = RUN / "probe.jsonl"
LOG.touch()
WEB = 8819
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9353", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="rvf1verif181")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[((?:f\d+)?e\d+)\]')
TAG = "rvf1"


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(PROJ), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=ROOT, timeout=120)
    return p.returncode, p.stdout + p.stderr


def probe():
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == TAG]
    return max(rows, key=lambda r: r["wall"])["x"] if rows else {}


def main():
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        sha = subprocess.run(["shasum", str(PROJ / "abx/page.py")], capture_output=True, text=True).stdout.split()[0]
        print(f"abx project: {PROJ}; page.py sha1: {sha}; page: {PAGE}", flush=True)
        if "--text" in ARGS:
            code, out = abx("open", f"{BASE}/{PAGE}?tag={TAG}")
            time.sleep(0.5)
            print(abx("text")[1])
        total = {}
        for el, role, name in TARGETS:
            print(f"\n== {el} ({role} {name!r})", flush=True)
            ok = 0
            for i in range(TRIES):
                code, out = abx("open", f"{BASE}/{PAGE}?tag={TAG}")
                assert code == 0, out
                time.sleep(0.5)
                code, snap = abx("snapshot")
                refs = {(m[1], m[2]): m[3] for m in map(REF.match, snap.splitlines()) if m}
                t0 = int(time.time() * 1000)
                code, out = abx("click", refs.get((role, name), "e0"))
                after = probe()
                landed = [c for c in after.get("clicks", []) if c["el"] == el and c["clicked"] == el
                          and c["wall"] >= t0]
                ok += code == 0 and len(landed) == 1
                print(f"  try {i + 1}: ref={refs.get((role, name))} exit={code} {out.splitlines()[0] if out else ''!r} "
                      f"landed on {el}={len(landed)} at={[(c['x'], c['y']) for c in landed]} "
                      f"page wheels={after.get('wheels')}", flush=True)
            total[el] = ok
        print(f"\nSUMMARY landed of {TRIES}:", json.dumps(total))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()


if __name__ == "__main__":
    main()
