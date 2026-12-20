#!/usr/bin/env python3
"""#182 verifier r1: the issue's Done-when plus layouts the tests miss, as real `abx` commands in a throwaway Chrome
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

        print("\n== D. Done-when on strip.html (opened after index.html, so a history entry is behind it): Dec 25, "
              "Away button; then Dec 30 and Dec 1, whose last gesture asks the strip to scroll past its end/start")
        abx("open", BASE + "/index.html?tag=v0")
        abx("open", BASE + "/strip.html?tag=v")
        s = abx("snapshot").stdout
        print(page_state())
        for name in ("Dec 25", "Away button", "Dec 30", "Dec 1"):
            act("click", s, "button", name)
        abx("snapshot", quiet=True)
        print("  after Dec 1, page title/url per the last click's output line; text:", abx("text", quiet=True).stdout.splitlines()[:2])
        probe("v")

        print("\n== H. strip-hunt.html: Long 40, Long 80, Slide 3, Corner, Blk 9, hover Hov 9")
        abx("open", BASE + "/strip-hunt.html?tag=h")
        s = abx("snapshot").stdout
        for cmd, name in (("click", "Long 40"), ("click", "Long 80"), ("click", "Slide 3"), ("click", "Corner"),
                          ("click", "Blk 9"), ("hover", "Hov 9")):
            act(cmd, s, "button", name)
        probe("h")

        print("\n== F. strip-frame.html: strip.html in a same-origin iframe, Dec 25 inside it")
        abx("open", BASE + "/strip-frame.html?tag=fo")
        s = abx("snapshot").stdout
        r = ref(s, "button", "Dec 25")
        print(f"  ref of Dec 25 in the frame: {r}")
        abx("click", r)
        probe("vf")

        print("\n== N. strip-frame-narrow.html: strip.html in a 400 px iframe (strip runs past the frame's edge), Dec 5 and "
              "Dec 12 inside it, each from a fresh page")
        for name in ("Dec 5", "Dec 12", "Dec 5", "Dec 12"):
            abx("open", BASE + "/strip-frame-narrow.html?tag=no")
            s = abx("snapshot", quiet=True).stdout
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
