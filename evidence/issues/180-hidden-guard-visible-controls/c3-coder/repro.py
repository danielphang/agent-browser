#!/usr/bin/env python3
"""c3-coder clip repro (copied from r2-review2/repro.py; ports, page and targets changed) (#180 RV2-1, RVV1-1): real `abx` (project argv[1]) against a throwaway Chrome on 9342 and a static server on
8792 serving this folder (never 9222, never a real profile). For each target on clip.html: a fresh load, the snapshot
line, `abx click` on its ref, then the snapshot header, whose title shows what the page saw. With `checks`, the same
for the five new fixtures on stealth-check/www/checks.html (argv[3]: that folder), whose title shows nothing.

    python3 repro.py <abx project dir> [checks <www dir>] > out.txt
"""
import os, re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = Path(sys.argv[1]).resolve()
RUN = Path(tempfile.mkdtemp(prefix="abx-c3coder180-"))
ENV = dict(os.environ, ABX_PORT="9342", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="it")
TARGETS = (("link", "Free round O1"), ("link", "Free round O2"), ("checkbox", "Clipped alerts O3"),
           ("link", "Free round V2"), ("link", "Free round V3"), ("link", "Free round V8"),
           ("checkbox", "Clipped alerts W1"), ("link", "Card link V9"), ("checkbox", "Plain toggle T"),
           ("link", "Normal link K"))
PAGE, WWW = "clip.html", HERE
if sys.argv[2:3] == ["checks"]:
    PAGE, WWW, TARGETS = "checks.html", Path(sys.argv[3]).resolve(), (
        ("link", "Free fitting"), ("link", "Free range balls"), ("link", "Free club rental"), ("checkbox", "Text alerts"),
        ("checkbox", "Push alerts"))


def abx(*a):
    p = subprocess.run(["uv", "run", "-q", "--project", str(PROJ), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def main():
    for d in ("profile", "home"):
        (RUN / d).mkdir(parents=True, exist_ok=True)
    print(f"# abx project {PROJ}; run dir {RUN}", flush=True)
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8792", "--bind", "127.0.0.1", "-d", str(WWW)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    results = []
    try:
        time.sleep(0.5)
        for role, name in TARGETS:
            abx("open", f"http://127.0.0.1:8792/{PAGE}")
            s = abx("snapshot").stdout
            line = next((ln for ln in s.splitlines() if role in ln and f'"{name}' in ln), "")
            m = re.search(r"\[(e\d+)\]", line)
            print(f"# target {role} {name!r}: snapshot line {line.strip()!r}", flush=True)
            r = abx("click", m.group(1) if m else "e0")
            time.sleep(1.0)
            after = abx("snapshot").stdout.splitlines()
            out = (r.stdout + r.stderr).strip().splitlines()
            results.append(f"RESULT {name!r}: exit={r.returncode} line1={out[:1]} page={after[1:2]}")
    finally:
        srv.terminate()
        subprocess.run(["pkill", "-f", "--", str(RUN / "profile")])
    print("\n".join(results), flush=True)


main()
