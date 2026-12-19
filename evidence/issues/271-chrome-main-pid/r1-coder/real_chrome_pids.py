"""#271 proof on a real Chrome: start a throwaway Chrome (lane A2 port 9350, scratch profile) with three local pages,
then compare the old and new `chrome_main_pid()` patterns against its browser and helper processes.

Run from the worktree root: ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2-271 \
    uv run --project abx python evidence/issues/271-chrome-main-pid/r1-coder/real_chrome_pids.py
Exit 0 when the harness's pid is the CDP listener and the SingletonLock pid, with no --type= flag; 1 otherwise."""
import importlib.util
import subprocess
import sys
import time
from pathlib import Path

from abx import chrome

ROOT = Path(__file__).resolve().parents[4]
sys.argv = [str(ROOT / "stealth-check" / "t_abx.py")]
spec = importlib.util.spec_from_file_location("t_abx", sys.argv[0])
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)


def pgrep(pattern):
    return [int(p) for p in subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True).stdout.split()]


def describe(pid):
    argv = chrome.command_line(pid)
    binary = argv.split(" --", 1)[0].rsplit("/", 1)[-1]
    return f"pid {pid}: {binary!r} type={next((a for a in argv.split() if a.startswith('--type=')), None)}"


pages = [f"file://{ROOT}/stealth-check/www/{p}" for p in ("index.html", "page2.html", "fields.html")]
subprocess.run(["open", "-gna", "Google Chrome", "--args", f"--user-data-dir={t.PROFILE}",
                f"--remote-debugging-port={t.CDP_PORT}", "--remote-debugging-address=127.0.0.1", "--no-first-run",
                "--no-default-browser-check", *pages], check=True)
try:
    for _ in range(100):
        if chrome.chrome_pid(t.CDP_PORT) and len(pgrep(f"--type=renderer.*user-data-dir={t.PROFILE}")) >= 3:
            break
        time.sleep(0.2)
    time.sleep(1.0)
    old = pgrep(f"MacOS/Google Chrome .*--user-data-dir={t.PROFILE}")
    new = pgrep(f"MacOS/Google Chrome --.*user-data-dir={t.PROFILE}")
    print(f"profile: {t.PROFILE}")
    print(f"old pattern 'MacOS/Google Chrome .*--user-data-dir=<profile>' matches {len(old)} processes:")
    for pid in old:
        print("  " + describe(pid))
    print(f"old chrome_main_pid() would return the first: {describe(old[0]) if old else None}")
    print(f"new pattern 'MacOS/Google Chrome --.*user-data-dir=<profile>' matches {len(new)}: {new}")
    got, listener, lock = t.chrome_main_pid(), chrome.chrome_pid(t.CDP_PORT), chrome.profile_pid(t.PROFILE)
    flags = sorted(a for a in chrome.command_line(got).split() if a.startswith("--")) if got else []
    print(f"t_abx.chrome_main_pid() = {got}; CDP port {t.CDP_PORT} listener (lsof) = {listener}; "
          f"SingletonLock pid = {lock}")
    print(f"flags of pid {got}: {flags}")
    ok = got is not None and got == listener == lock and not any(f.startswith("--type=") for f in flags) and new == [got]
    print("RESULT", "PASS" if ok else "FAIL")
finally:
    for sig in ("-TERM", "-KILL"):
        subprocess.run(["pkill", sig, "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
        time.sleep(1.5)
    print(f"left running on the profile after cleanup: {pgrep(f'user-data-dir={t.PROFILE}')}")
sys.exit(0 if ok else 1)
