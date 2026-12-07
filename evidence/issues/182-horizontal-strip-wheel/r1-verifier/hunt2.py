#!/usr/bin/env python3
"""#182 verifier r1 (repeat trials of hunt.py's S and N cases): the issue's Done-when plus layouts the tests miss, as real `abx` commands in a throwaway Chrome
(port 9335, scratch profile; probe server on 8783 serving a copy of the worktree's stealth-check/www plus
r1-verifier/pages). Run the same script against main's abx and the branch's abx:

    uv run --project abx python <this file> <abx project dir> <label>

Prints each command's exit code and stdout, the page's own `picked/hovered/wheel` text after each command and the
wall time, then what the probe saw (mousedowns, wheel events, programmatic scrolls)."""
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
RUN = Path(tempfile.mkdtemp(prefix=f"abx-182v-{LABEL}-"))
WWW = RUN / "www"
LOG = RUN / "probe.jsonl"
LOG.touch()
WEB = 8783
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="verify182")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[((?:f\d+)?e\d+)\]')


def abx(*a, quiet=False):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=ROOT, timeout=300)
    if not quiet:
        out = " | ".join(p.stdout.strip().splitlines()[:3])
        print(f"$ abx {' '.join(a)}\n  exit={p.returncode} ({time.time() - t0:.1f} s) out={out!r}"
              f"{' stderr=' + repr(p.stderr.strip()[-300:]) if p.stderr.strip() else ''}", flush=True)
    return p


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), "e0")


def page_state():
    t = abx("text", quiet=True).stdout
    got = [re.search(p, t) for p in (r"picked \S+", r"hovered \S+", r"wheel dx=-?\d+ dy=-?\d+")]
    return "  page: " + "; ".join(m[0] for m in got if m)


def act(cmd, snap, role, name):
    abx(cmd, ref(snap, role, name))
    print(page_state(), flush=True)


def probe(tag):
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == tag]
    p = max(rows, key=lambda r: r["wall"]) if rows else {}
    x = p.get("x", {})
    print(f"  probe[{tag}]: wheels={x.get('wheels')} scrolls={x.get('scrolls')} "
          f"scrollNoWheel={x.get('scrollNoWheel')} noWheelLog={x.get('noWheelLog')} "
          f"mousedowns={[c['el'] for c in x.get('clicks', [])]}", flush=True)


def main():
    shutil.copytree(ROOT / "stealth-check/www", WWW)
    for f in (HERE / "pages").iterdir():
        shutil.copy(f, WWW)
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        page = (ABX / "abx/page.py").read_text()
        print(f"label={LABEL} abx={ABX} sideways wheel in page.py: {'_wheel_across' in page}")
        print("\n== S. strip-hunt.html full-width snap carousel, each click from a fresh page: Slide 2 x3, Slide 3 x2")
        for name in ("Slide 2", "Slide 2", "Slide 2", "Slide 3", "Slide 3"):
            abx("open", BASE + "/strip-hunt.html?tag=s", quiet=True)
            s = abx("snapshot", quiet=True).stdout
            act("click", s, "button", name)
        print("\n== N2. strip-frame-narrow.html, Dec 12 x6 and Dec 20 x2, each from a fresh page (pointer may land past the "
              "frame's right edge)")
        for name in ("Dec 12",) * 6 + ("Dec 20",) * 2:
            abx("open", BASE + "/strip-frame-narrow.html?tag=no", quiet=True)
            s = abx("snapshot", quiet=True).stdout
            print(f"  {name}:", end=" ")
            abx("click", ref(s, "button", name))
            probe("vn")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"\nrun dir: {RUN}")


if __name__ == "__main__":
    main()
