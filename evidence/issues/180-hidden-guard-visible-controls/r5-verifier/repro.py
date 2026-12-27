#!/usr/bin/env python3
"""r5-verifier (#180, burn-down loop 6): main-vs-branch run (copied from r4-verifier2/repro.py; pages and targets
changed). Real `abx` from the project in argv[1] against a throwaway Chrome on 9343 and a static server on 8793 (never
9222, never a real profile). One fresh load per target. Pages: rf4-coder/rf4.html (the fix wave's mask and filter
shapes), r4-verifier2/r4v2.html (the carried clip shapes and controls), stealth-check/www/checks.html (argv[2]: the
issue's Done-when shapes, check 317's and check 318's fixtures), r5.html and r5gray.html in this folder (this round's
probes of the fix wave's rule). Titles on the probe pages log what the page saw; on checks.html the target's snapshot
line after the click shows whether it ticked, and the url= line whether a link was followed.

    python3 repro.py <abx project dir> <www dir> > out.txt
"""
import os, re, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ, WWW = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
RUN = Path(tempfile.mkdtemp(prefix="abx-r5v-180-"))
ENV = dict(os.environ, ABX_PORT="9343", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="it")
R5 = (("checkbox", "Veiled row MF1"), ("checkbox", "Masked row MM1"), ("checkbox", "Faded row MO1"),
      ("checkbox", "Clipped row MC1"), ("checkbox", "Gray toggle TF1"), ("checkbox", "Plain row MU"),
      ("link", "Plain box link P1"), ("link", "Normal link K"))
PAGES = (
    (HERE.parent / "rf4-coder", "rf4.html", (("link", "Free round M1"), ("link", "Free round M2"),
                                             ("link", "Free round F1"), ("link", "Free round G1"),
                                             ("checkbox", "Filtered alerts L1"), ("checkbox", "Masked alerts L2"),
                                             ("link", "Card link D1"), ("link", "Plain box link P1"),
                                             ("checkbox", "Plain toggle T"), ("link", "Normal link K"))),
    (HERE.parent / "r4-verifier2", "r4v2.html", (("link", "Free round O1"), ("link", "Free round O2"),
                                                 ("checkbox", "Clipped alerts O3"), ("link", "Free round V2"),
                                                 ("link", "Free round V3"), ("link", "Free round V8"),
                                                 ("checkbox", "Clipped alerts W1"), ("link", "Card link V9"),
                                                 ("checkbox", "Plain toggle T"), ("link", "Normal link K"),
                                                 ("link", "Free round S1"), ("checkbox", "Static clip S6"),
                                                 ("link", "Free round M1"), ("link", "Free round F1"),
                                                 ("link", "Free round X1"), ("link", "Plain box link P1"))),
    (WWW, "checks.html", (("checkbox", "Twilight rate"), ("checkbox", "Select row 3"), ("checkbox", "Dark mode"),
                          ("radio", "2 players"), ("link", "Course photo"), ("link", "Book tee times"),
                          ("link", "Tee sheet"), ("link", "Pebble Beach, 18 holes"), ("checkbox", "Keep me posted"),
                          ("link", "Free fitting"), ("link", "Free range balls"), ("link", "Free club rental"),
                          ("checkbox", "Text alerts"), ("checkbox", "Push alerts"), ("link", "Free cart"),
                          ("link", "Free caddie"), ("link", "Free green fee"), ("checkbox", "Tee alerts"),
                          ("checkbox", "Score alerts"))),
    (HERE, "r5.html", R5),
    (HERE, "r5gray.html", R5),
)


def abx(*a):
    p = subprocess.run(["uv", "run", "-q", "--project", str(PROJ), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def line_for(snap, role, name):
    return next((ln.strip() for ln in snap.splitlines() if role in ln and f'"{name}' in ln), "")


def main():
    for d in ("profile", "home"):
        (RUN / d).mkdir(parents=True, exist_ok=True)
    print(f"# abx project {PROJ}; run dir {RUN}", flush=True)
    results = []
    try:
        for www, page, targets in PAGES:
            srv = subprocess.Popen([sys.executable, "-m", "http.server", "8793", "--bind", "127.0.0.1", "-d", str(www)],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                time.sleep(0.5)
                for role, name in targets:
                    abx("open", f"http://127.0.0.1:8793/{page}")
                    line = line_for(abx("snapshot").stdout, role, name)
                    m = re.search(r"\[(e\d+)\]", line)
                    print(f"# target {page} {role} {name!r}: snapshot line {line!r}", flush=True)
                    t0 = time.monotonic()
                    r = abx("click", m.group(1) if m else "e0")
                    dt = time.monotonic() - t0
                    time.sleep(1.0)
                    after = abx("snapshot").stdout
                    out = (r.stdout + r.stderr).strip().splitlines()
                    results.append(f"RESULT {page} {name!r}: exit={r.returncode} out={out[:2]} "
                                   f"page={after.splitlines()[:2]} after={line_for(after, role, name)!r} click_s={dt:.1f}")
            finally:
                srv.terminate()
                srv.wait()
    finally:
        subprocess.run(["pkill", "-f", "--", str(RUN / "profile")])
    print("\n".join(results), flush=True)


main()
