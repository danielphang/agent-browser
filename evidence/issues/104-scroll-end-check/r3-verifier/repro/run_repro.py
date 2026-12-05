#!/usr/bin/env python3
"""r1-r3 verifier reproduction for #104: `abx scroll down 20000` over scrollers abx's SCROLLED_JS may not see.
usage: run_repro.py <abx project dir> <label>   (from the worktree root)
Throwaway Chrome on 9335 + throwaway profile; local server on 8781 serving stealth-check/www with the repro pages
copied in for the run and removed after. Never touches 9222 or any real profile."""
import os, shutil, socket, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path.cwd()
ABX, LABEL = Path(sys.argv[1]).resolve(), sys.argv[2]
HERE = Path(__file__).resolve().parent
WWW = ROOT / "stealth-check" / "www"
SCR = Path(os.environ["SCRATCH"]) / f"repro-{LABEL}-{time.strftime('%H%M%S')}"
PROFILE, HOME = SCR / "profile", SCR / "home"
for d in (PROFILE, HOME): d.mkdir(parents=True)
PAGES = sorted((HERE / "pages").glob("v-*.html"))
for p in PAGES: shutil.copy(p, WWW / p.name)
# ONLY=<a,b>: run just these pages (names under stealth-check/www, e.g. longlist.html)
if os.environ.get("ONLY"): PAGES = [WWW / n for n in os.environ["ONLY"].split(",")]
for port in (9335, 8781):
    with socket.socket() as s:
        assert s.connect_ex(("127.0.0.1", port)) != 0, f"port {port} busy"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT="vr")
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(SCR / "log.jsonl"), "8781"])

def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True, timeout=120)
    print(f"$ abx {' '.join(a)}  [exit {p.returncode}] [{time.time() - t0:.1f}s]\n{p.stdout}{p.stderr}", flush=True)

try:
    time.sleep(1)
    print(f"# abx project: {ABX} ({LABEL}); git: {subprocess.run(['git','-C',str(ABX),'rev-parse','HEAD'],capture_output=True,text=True).stdout.strip() or 'export'}")
    for p in PAGES:
        print(f"## {p.name}: title shows the scroller's top/max after the command")
        abx("open", f"http://127.0.0.1:8781/{p.name}")
        for amount in os.environ.get("STEPS", "20000,20000").split(","):  # r3: STEPS=3500,20000 etc.
            abx("scroll", "down", amount)
        if os.environ.get("ONLY"): abx("text", "--max", "60")
finally:
    srv.terminate()
    for p in sorted((HERE / "pages").glob("v-*.html")): (WWW / p.name).unlink(missing_ok=True)
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"])
    time.sleep(1)
