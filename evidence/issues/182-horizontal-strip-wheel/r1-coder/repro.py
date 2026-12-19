#!/usr/bin/env python3
"""#182 reproduction: real `abx` commands on stealth-check/www/strip.html and r1-coder/pages/strip-extra.html in a
throwaway Chrome (port 9335, scratch profile, probe server on 8782 serving a copy of stealth-check/www plus the extra
page). Prints each command's exit code and first line, the page's own `picked …` and per-axis wheel totals after each
click, then what the probe saw (mousedowns, wheel events, programmatic scrolls). Run from the worktree root:

    uv run --project abx python evidence/issues/182-horizontal-strip-wheel/r1-coder/repro.py
"""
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
RUN = Path(tempfile.mkdtemp(prefix="abx-182-"))
WWW = RUN / "www"
LOG = RUN / "probe.jsonl"
LOG.touch()
WEB = 8782
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="repro182")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[(e\d+)\]')


def abx(*a, quiet=False):
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=ROOT, timeout=180)
    if not quiet:
        print(f"$ abx {' '.join(a)}\n  exit={p.returncode} line1={p.stdout.splitlines()[0] if p.stdout else ''!r}"
              f"{' stderr=' + repr(p.stderr.strip()[-200:]) if p.stderr.strip() else ''}", flush=True)
    return p


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), "e0")


def page_state():
    t = abx("text", quiet=True).stdout
    picked = re.search(r"picked (\S+)", t)
    wheel = re.search(r"wheel dx=(-?\d+) dy=(-?\d+)", t)
    return f"picked={picked[1] if picked else None} wheel={wheel[0] if wheel else None}"


def click(snap, role, name):
    t0 = time.time()
    abx("click", ref(snap, role, name))
    print(f"  page: {page_state()}  ({time.time() - t0:.1f} s)", flush=True)


def probe(tag):
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == tag]
    p = max(rows, key=lambda r: r["wall"]) if rows else {}
    x = p.get("x", {})
    print(f"  probe[{tag}]: inner={p.get('inner')} wheels={x.get('wheels')} scrolls={x.get('scrolls')} "
          f"scrollNoWheel={x.get('scrollNoWheel')} noWheelLog={x.get('noWheelLog')} "
          f"mousedowns={[c['el'] for c in x.get('clicks', [])]}", flush=True)


def main():
    shutil.copytree(ROOT / "stealth-check/www", WWW)
    shutil.copy(HERE / "pages/strip-extra.html", WWW)
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "diff", "--stat", "--", "abx/abx"], capture_output=True, text=True).stdout
        print(f"git HEAD: {head}; abx/abx changes vs HEAD: {dirty.strip() or 'none'}")

        print("\n== strip.html: Dec 8 (past the strip's edge), Dec 25 (past the viewport's edge), Dec 3 (then left of "
              "the strip), Away button (off screen, no scroller), Menu item (fixed, beside the strip)")
        abx("open", BASE + "/strip.html?tag=r")
        s = abx("snapshot").stdout
        print(f"  page: {page_state()}")
        for name in ("Dec 8", "Dec 25", "Dec 3", "Away button", "Menu item"):
            click(s, "button", name)
        probe("r")

        print("\n== strip-extra.html: A Slot 9 (strip below a pane's fold), B Card 6 (scroll-snap), C Drop item "
              "(absolute, escapes the strip), D Rtl 10 (right-to-left strip)")
        abx("open", BASE + "/strip-extra.html?tag=x")
        s = abx("snapshot").stdout
        for name in ("Slot 9", "Card 6", "Drop item", "Rtl 10"):
            click(s, "button", name)
        probe("x")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"\nrun dir: {RUN}")


if __name__ == "__main__":
    main()
