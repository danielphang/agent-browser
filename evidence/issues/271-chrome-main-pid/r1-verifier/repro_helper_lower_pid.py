"""#271 verifier reproduction, main vs branch, on a real throwaway Chrome.

Phase 1 launches Chrome on a scratch profile with local pages and copies one real renderer's command line. Phase 2
starts a stand-in process carrying that renderer's command line (profile rewritten) BEFORE a second Chrome launch, so
the stand-in holds a lower pid than the browser, as a helper does after a pid wrap. Then each given t_abx.py's
chrome_main_pid() is called and its pid run through the harness's "launch: exact Chrome flags" check.

Usage (worktree root): uv run --project abx python <this> <label>=<path to t_abx.py> ...
Env: ABX_IT_CDP_PORT (ad hoc, 9351), ABX_IT_BASE (scratch). Exit 0 when every module returned the browser's pid."""
import importlib.util
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from abx import chrome

PORT = int(os.environ["ABX_IT_CDP_PORT"])
BASE = Path(os.environ["ABX_IT_BASE"])
WWW = Path(__file__).resolve().parents[4] / "stealth-check" / "www"
PAGES = [f"file://{WWW}/{p}" for p in ("index.html", "page2.html", "fields.html")]


def load(label, path):
    sys.argv = [path]
    spec = importlib.util.spec_from_file_location(f"t_abx_{label}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pgrep(pattern):
    return [int(p) for p in subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True).stdout.split()]


def launch(profile):
    profile.mkdir(parents=True, exist_ok=True)
    subprocess.run(["open", "-gna", "Google Chrome", "--args", f"--user-data-dir={profile}",
                    f"--remote-debugging-port={PORT}", "--remote-debugging-address=127.0.0.1", "--no-first-run",
                    "--no-default-browser-check", *PAGES], check=True)
    for _ in range(100):
        if chrome.chrome_pid(PORT) and len(pgrep(f"--type=renderer.*user-data-dir={profile}")) >= 3:
            break
        time.sleep(0.2)
    time.sleep(1.0)


def kill(profile):
    for sig in ("-TERM", "-KILL"):
        subprocess.run(["pkill", sig, "-f", f"user-data-dir={profile}"], capture_output=True)
        time.sleep(1.5)
    print(f"left running on {profile.name}: {pgrep(f'user-data-dir={profile}')}")


mods = dict(a.split("=", 1) for a in sys.argv[1:])
mods = {label: load(label, path) for label, path in mods.items()}
run = BASE / time.strftime("repro-%Y%m%d-%H%M%S")
p1, p2 = run / "p1", run / "p2"

print("== phase 1: real Chrome on p1, every process carrying its profile")
launch(p1)
try:
    every = pgrep(f"user-data-dir={p1}")
    new = pgrep(f"MacOS/Google Chrome --.*user-data-dir={p1}")
    old = pgrep(f"MacOS/Google Chrome .*--user-data-dir={p1}")
    for pid in every:
        cl = chrome.command_line(pid)
        kind = next((a for a in cl.split() if a.startswith("--type=")), "(browser)")
        print(f"  pid {pid} {kind:<22} old={'Y' if pid in old else '-'} new={'Y' if pid in new else '-'} "
              f"binary={cl.split(' --', 1)[0].rsplit('/', 1)[-1]!r}")
    print(f"  CDP listener={chrome.chrome_pid(PORT)} SingletonLock pid={chrome.profile_pid(p1)} new-pattern={new}")
    renderer = next(p for p in every if "--type=renderer" in chrome.command_line(p))
    real = chrome.command_line(renderer)
finally:
    kill(p1)
binary, flags = real.split(" --", 1)
print(f"  copied renderer {renderer}: binary={binary!r}")

print("== phase 2: stand-in renderer first, then real Chrome on p2")
stand_dir = Path(tempfile.mkdtemp(dir=run))
exe = stand_dir / binary.lstrip("/")
exe.parent.mkdir(parents=True)
exe.write_text("import time\ntime.sleep(120)\n")
stand = subprocess.Popen([sys.executable, str(exe), *("--" + flags.replace(str(p1), str(p2))).split(" ")])
time.sleep(0.5)
print(f"  stand-in pid {stand.pid}: {chrome.command_line(stand.pid)[:160]}...")
launch(p2)
ok = True
try:
    browser, lock = chrome.chrome_pid(PORT), chrome.profile_pid(p2)
    print(f"  browser: CDP listener={browser} SingletonLock pid={lock}; stand-in pid {stand.pid} "
          f"{'<' if stand.pid < browser else '>='} browser pid")
    print(f"  old pattern matches {len(pgrep(f'MacOS/Google Chrome .*--user-data-dir={p2}'))} processes, "
          f"new pattern {pgrep(f'MacOS/Google Chrome --.*user-data-dir={p2}')}")
    want = sorted([f"--user-data-dir={p2}", f"--remote-debugging-port={PORT}", "--remote-debugging-address=127.0.0.1",
                   "--no-first-run", "--no-default-browser-check"])
    for label, t in mods.items():
        t.PROFILE = p2
        cp = t.chrome_main_pid()
        cmdline = subprocess.run(["ps", "-o", "command=", "-p", str(cp)], capture_output=True, text=True).stdout.strip()
        got = sorted(a for a in cmdline.split() if a.startswith("--"))
        types = [a for a in got if a.startswith("--type=")]
        verdict = "PASS" if got == want else "FAIL"
        print(f"  [{label}] chrome_main_pid()={cp} ({'browser' if cp == browser else 'stand-in' if cp == stand.pid else '?'})"
              f" -> 'launch: exact Chrome flags' {verdict}; --type= flags {types}; {len(got)} flags")
        ok &= cp == browser
finally:
    stand.kill()
    stand.wait()
    kill(p2)
print("RESULT", "every module returned the browser" if ok else "a module returned a non-browser pid")
sys.exit(0 if ok else 1)
