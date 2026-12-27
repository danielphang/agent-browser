#!/usr/bin/env python3
"""rf4-coder mask/filter repro (#180 R4V-1; copied from c3-coder/repro.py, ports, page and targets changed): real
`abx` (project argv[1]) against a throwaway Chrome on 9341 and a static server on 8781 serving this folder (never
9222, never a real profile). For each target on rf4.html: a fresh load, the snapshot line, `abx click` on its ref,
then the snapshot header, whose title shows what the page saw (down:, click:, change:, wheel:, hash:).

    python3 repro.py <abx project dir> > out.txt
"""
import os, re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = Path(sys.argv[1]).resolve()
RUN = Path(tempfile.mkdtemp(prefix="abx-rf4coder180-"))
ENV = dict(os.environ, ABX_PORT="9341", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="it")
TARGETS = (("link", "Free round M1"), ("link", "Free round M2"), ("link", "Free round F1"), ("link", "Free round G1"),
           ("checkbox", "Filtered alerts L1"), ("checkbox", "Masked alerts L2"), ("link", "Card link D1"),
           ("link", "Plain box link P1"), ("checkbox", "Plain toggle T"), ("link", "Normal link K"))


def abx(*a):
    p = subprocess.run(["uv", "run", "-q", "--project", str(PROJ), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def main():
    for d in ("profile", "home"):
        (RUN / d).mkdir(parents=True, exist_ok=True)
    print(f"# abx project {PROJ}; run dir {RUN}", flush=True)
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8781", "--bind", "127.0.0.1", "-d", str(HERE)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    results = []
    try:
        time.sleep(0.5)
        for role, name in TARGETS:
            abx("open", "http://127.0.0.1:8781/rf4.html")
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
