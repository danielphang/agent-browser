#!/usr/bin/env python3
"""r1 review, #181 (copy of r2-verifier/vrepro2.py with its page, targets and ports swapped): real `abx` commands in a throwaway Chrome (port 9347, scratch profile, probe server on 8813) on
pages/rv-transform.html (served from a scratch copy of stealth-check/www plus pages/). Each target is clicked 3 times, each
time from a fresh `open` (so the target starts in its initial scroll state). Prints exit code + first line per try and
the probe's mousedowns on the target and wheel count. Usage, from the worktree root:

    uv run --project abx python <this> <abx project dir>      # e.g. abx (branch) or a checkout of main's abx
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path.cwd()
PROJ = Path(sys.argv[1]).resolve()
HERE = Path(__file__).resolve().parent
RUN = Path(tempfile.mkdtemp(prefix="abx-181rv-"))
WWW = RUN / "www"
shutil.copytree(ROOT / "stealth-check/www", WWW)
for p in (HERE / "pages").iterdir():
    shutil.copy(p, WWW / p.name)
LOG = RUN / "probe.jsonl"
LOG.touch()
WEB = 8813
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9347", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="review181r1")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[((?:f\d+)?e\d+)\]')
TARGETS = [("sbtn", "rv", "button", "Scaled"), ("zbtn", "rv", "button", "Zoomed")]


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(PROJ), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=ROOT, timeout=120)
    return p.returncode, p.stdout


def probe(tag):
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == tag]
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
        src = subprocess.run(["git", "-C", str(PROJ), "rev-parse", "--short", "HEAD"], capture_output=True,
                             text=True).stdout.strip()
        print(f"abx project: {PROJ} (git HEAD there: {src or 'n/a'}); page.py sha1: "
              f"{subprocess.run(['shasum', str(PROJ / 'abx/page.py')], capture_output=True, text=True).stdout.split()[0]}",
              flush=True)
        total = {}
        for el, tag, role, name in TARGETS:
            print(f"\n== {el} ({role} {name!r}, probe tag {tag})", flush=True)
            ok = 0
            for i in range(3):
                code, out = abx("open", BASE + "/rv-transform.html?tag=rv")
                assert code == 0, out
                time.sleep(0.5)
                for _ in range(10):  # the iframe loads after the page
                    code, snap = abx("snapshot")
                    refs = {(m[1], m[2]): m[3] for m in map(REF.match, snap.splitlines()) if m}
                    if (role, name) in refs:
                        break
                    time.sleep(0.5)
                t0 = int(time.time() * 1000)
                code, out = abx("click", refs.get((role, name), "e0"))
                after = probe(tag)
                landed = [c for c in after.get("clicks", []) if c["el"] == el and c["wall"] >= t0]
                ok += code == 0 and len(landed) == 1
                print(f"  try {i + 1}: ref={refs.get((role, name))} exit={code} {out.splitlines()[0] if out else ''!r} "
                      f"mousedowns on {el} after the click={len(landed)} wheels on tag {tag} page={after.get('wheels')}", flush=True)
            total[el] = ok
        print("\nSUMMARY landed of 3:", json.dumps(total))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()


if __name__ == "__main__":
    main()
