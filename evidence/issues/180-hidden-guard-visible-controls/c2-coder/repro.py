#!/usr/bin/env python3
"""c2-coder repro: real `abx` (project argv[1]) against a throwaway Chrome on 9341 and a static server on 8791 serving
this folder (never 9222, never a real profile). For each toggle on c2.html: the snapshot line, `abx click` on its ref,
then the snapshot, whose title line (the page logs each mousedown as down:<id> and each change as change:<id>:<isTrusted>) shows what the page saw.

    python3 repro.py <abx project dir> > out.txt
"""
import os, re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = Path(sys.argv[1]).resolve()
RUN = Path(tempfile.mkdtemp(prefix="abx-c2coder-"))
ENV = dict(os.environ, ABX_PORT="9341", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="it")


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(PROJ), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def main():
    for d in ("profile", "home"):
        (RUN / d).mkdir(parents=True, exist_ok=True)
    print(f"# abx project {PROJ}; run dir {RUN}", flush=True)
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8791", "--bind", "127.0.0.1", "-d", str(HERE)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.5)
        for name in ("Email alerts", "Locked alerts", "Push alerts"):
            abx("open", "http://127.0.0.1:8791/c2.html")
            s = abx("snapshot").stdout
            line = next((ln for ln in s.splitlines() if "checkbox" in ln and name in ln), "")
            m = re.search(r"\[(e\d+)\]", line)
            print(f"# target {name!r}: snapshot line {line.strip()!r}", flush=True)
            r = abx("click", m.group(1) if m else "e0")
            time.sleep(1.0)
            after = abx("snapshot").stdout.splitlines()
            print(f"RESULT {name!r}: click exit={r.returncode} out={r.stdout.strip().splitlines()[:2]} "
                  f"page={after[1:2]} box={[ln.strip() for ln in after if 'checkbox' in ln and name in ln]}", flush=True)
    finally:
        srv.terminate()
        subprocess.run(["pkill", "-f", "--", str(RUN / "profile")])


main()
