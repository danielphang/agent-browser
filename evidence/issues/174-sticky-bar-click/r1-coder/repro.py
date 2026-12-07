#!/usr/bin/env python3
"""#174 reproduction: real `abx` commands on stealth-check/www/sticky.html in a throwaway Chrome (port 9335, scratch
profile, probe server on 8781). Prints each command's exit code and first line, then what the page's probe saw
(mousedowns on the target, wheel events, programmatic scrolls). Run from the worktree root:

    uv run --project abx python evidence/issues/174-sticky-bar-click/r1-coder/repro.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
RUN = Path(tempfile.mkdtemp(prefix="abx-174-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
WEB = 8781
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="repro174")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[(e\d+)\]')


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=ROOT, timeout=120)
    print(f"$ abx {' '.join(a)}\n  exit={p.returncode} line1={p.stdout.splitlines()[0] if p.stdout else ''!r}"
          f"{' stderr=' + repr(p.stderr.strip()[-200:]) if p.stderr.strip() else ''}", flush=True)
    return p


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), "e0")


def probe(tag):
    time.sleep(1.5)
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.strip().startswith("{")]
    rows = [r for r in rows if r.get("tag") == tag]
    return max(rows, key=lambda r: r["wall"]) if rows else {}


def report(tag, target):
    p = probe(tag)
    x = p.get("x", {})
    downs = [c["el"] for c in x.get("clicks", [])]
    print(f"  probe[{tag}]: inner={p.get('inner')} scrollY={p.get('scrollY')} wheels={x.get('wheels')} "
          f"scrollNoWheel={x.get('scrollNoWheel')} mousedowns={downs} target {target!r} pressed={target in downs}",
          flush=True)


def main():
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"),
                            str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        print(f"git HEAD: {subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()}")

        print("\n== row under the sticky header, after `abx scroll down 300`")
        abx("open", BASE + "/sticky.html?tag=hdr")
        abx("scroll", "down", "300")
        s = abx("snapshot")
        abx("click", ref(s.stdout, "button", "Row under header"))
        report("hdr", "hdrrow")

        print("\n== row under the fixed footer, from a fresh load; then the retry SKILL.md allows (new snapshot)")
        abx("open", BASE + "/sticky.html?tag=ftr")
        for _ in range(2):
            s = abx("snapshot")
            r = abx("click", ref(s.stdout, "button", "Row under footer"))
            if r.returncode == 0:
                break
        report("ftr", "ftrrow")

        print("\n== link in the footer band under a full-page backdrop (?backdrop)")
        abx("open", BASE + "/sticky.html?tag=bd&backdrop=1")
        s = abx("snapshot")
        abx("click", ref(s.stdout, "link", "Footer link"))
        report("bd", "ftrlink")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"\nrun dir: {RUN}")


if __name__ == "__main__":
    main()
