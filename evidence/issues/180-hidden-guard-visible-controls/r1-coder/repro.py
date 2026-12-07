#!/usr/bin/env python3
"""#180 reproduction on stealth-check/www/checks.html: real `abx` against a throwaway Chrome on 9335 and the probe
server on 8771, like stealth-check/t_abx.py (never 9222 or a real profile). For each control: its snapshot line, the
`abx click` result, the mousedowns and change events the page logged during it, and the URL after it.

    uv run --project abx python evidence/issues/180-hidden-guard-visible-controls/r1-coder/repro.py   (from the root)
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUN = Path(tempfile.gettempdir()) / "abx-it-180" / time.strftime("run-%Y%m%d-%H%M%S")
LOG = RUN / "probe.jsonl"
BASE = "http://127.0.0.1:8771"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="it")
TARGETS = [("checkbox", "Twilight rate", "twilight"), ("checkbox", "Select row 3", "row3"),
           ("checkbox", "Dark mode", "dark"), ("radio", "2 players", "p2"),
           ("link", "Course photo", "lnkimg"), ("link", "Book tee times", "lnkabs"), ("link", "Tee sheet", "lnkcontents"),
           ("link", "Pebble Beach, 18 holes", "lnkblock"),
           ("checkbox", "Keep me posted", "hpcheck"), ("checkbox", "I agree to the terms", "terms")]


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=ROOT, timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def probe():
    rows = [json.loads(ln) for ln in LOG.read_text().splitlines() if ln.startswith("{")]
    rows = [r for r in rows if r.get("page", "").endswith("checks.html")]
    return max(rows, key=lambda r: r["wall"]) if rows else {"x": {"clicks": [], "changes": []}, "fields": {}}


def main():
    for d in ("profile", "home"):
        (RUN / d).mkdir(parents=True, exist_ok=True)
    LOG.touch()
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                            str(LOG), "8771"])
    try:
        time.sleep(0.5)
        abx("open", BASE + "/checks.html")
        for role, name, el in TARGETS:
            s = abx("snapshot").stdout  # anew each time: a followed link changes the URL, which makes old refs stale
            line = next((ln.strip() for ln in s.splitlines() if ln.strip().startswith(f'- {role} "{name}"')), None)
            ref = re.search(r"\[(e\d+)\]", line or "")
            t0 = time.time() * 1000
            r = abx("click", ref.group(1) if ref else "e0")
            time.sleep(1.5)
            x = probe()
            downs = [c["el"] for c in x["x"]["clicks"] if c["wall"] >= t0]
            changes = [(c["ty"], c["el"], c["trusted"]) for c in x["x"]["changes"] if c["wall"] >= t0]
            url = next((ln for ln in r.stdout.splitlines() if ln.startswith("url=")), None)
            print(f"RESULT {el}: line={line!r} exit={r.returncode} out1={r.stdout.splitlines()[:2]} "
                  f"mousedowns={downs} changes={changes} value={x['fields'].get(el)!r} {url}\n", flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.kill()


main()
