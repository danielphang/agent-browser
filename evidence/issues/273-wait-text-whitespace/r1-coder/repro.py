"""#273 repro: abx open spaces.html on a throwaway Chrome, snapshot, then wait --text on strings copied from it.
usage: python repro.py <worktree root> <scratch dir>"""
import os, shutil, signal, subprocess, sys, time
from pathlib import Path

ROOT, SCRATCH = Path(sys.argv[1]), Path(sys.argv[2])
CDP_PORT, WEB_PORT = 9347, 8781
run = SCRATCH / time.strftime("run-%Y%m%d-%H%M%S")
profile, home = run / "profile", run / "home"
for d in (profile, home):
    d.mkdir(parents=True)
env = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(profile), ABX_HOME=str(home), ABX_PACE="0",
           ABX_AGENT="repro")
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"),
                        str(run / "probe.jsonl"), str(WEB_PORT)])
time.sleep(0.5)


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=env, capture_output=True,
                       text=True, cwd=ROOT)
    print(f"$ abx {' '.join(map(repr, a))}\n[exit {p.returncode}] [{time.time() - t0:.2f}s]\n--- stdout\n{p.stdout}"
          f"--- stderr\n{p.stderr}", flush=True)
    return p


try:
    print("git HEAD:", subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                                      text=True).stdout.strip())
    abx("open", f"http://127.0.0.1:{WEB_PORT}/spaces.html")
    abx("snapshot")
    abx("snapshot", "--all")
    t = abx("text")
    print("text repr:", repr(t.stdout))
    for s in ["Tee times Monday", "Price: $45 · 4 spots", "Price: $45", "Book now", "7:05 AM $45",
              "Price: $45", "7:05 AM\t$45"]:
        abx("wait", "--text", s, "--timeout", "3")
    abx("wait", "--text", "Price: $46", "--timeout", "2")
finally:
    srv.terminate()
    out = subprocess.run(["pgrep", "-f", f"--user-data-dir={profile}"], capture_output=True, text=True).stdout.split()
    for pid in out:
        with __import__("contextlib").suppress(ProcessLookupError):
            os.kill(int(pid), signal.SIGTERM)
    time.sleep(1)
    shutil.rmtree(profile, ignore_errors=True)
