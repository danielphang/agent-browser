"""Run one stealth-check/t_abx.py check function with t_abx's own server, Chrome and helpers.

    ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=<dir> uv run --project abx python <this file> <worktree> <fn>

<fn> is a t_abx.py function, or `file.py:func` for a function in another file that takes the t_abx module.

Prints t_abx's PASS/FAIL lines and the SUMMARY line; exit 1 if any check failed. Copied from
evidence/issues/359-shop-journey/r1-coder/run_check.py. Also records the frontmost app and starts t_abx's focus
monitor, as run_checks does, so a focus check reads samples and reports NOT-EXERCISED on a locked screen."""
import importlib.util
import subprocess
import sys
import threading
import time
from pathlib import Path

root, fn = Path(sys.argv[1]).resolve(), sys.argv[2]
sys.argv = ["t_abx.py"]
spec = importlib.util.spec_from_file_location("t_abx", root / "stealth-check" / "t_abx.py")
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
assert not t.port_open(t.CDP_PORT) and not t.port_open(t.WEB_PORT), "port in use"
srv = subprocess.Popen([sys.executable, str(t.SC / "server.py"), str(t.SC / "www"), str(t.LOG), str(t.WEB_PORT),
                        str(t.HDRLOG)])
try:
    for _ in range(50):
        try:
            t.DIRECT.open(t.BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    pid, bundle = t.chrome.frontmost()
    t.PRE_FRONT.update(pid=pid, bundle=bundle)
    threading.Thread(target=t.monitor, daemon=True).start()
    time.sleep(0.5)
    if ":" in fn:
        path, name = fn.split(":")
        mspec = importlib.util.spec_from_file_location("extra", path)
        extra = importlib.util.module_from_spec(mspec)
        mspec.loader.exec_module(extra)
        getattr(extra, name)(t)
    else:
        getattr(t, fn)()
finally:
    t._stop.set()
    subprocess.run(["pkill", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
rc = t.exit_code(t.RESULTS)
print(t.summary(t.RESULTS, rc))
print(f"run dir: {t.RUN}")
print(f"transcript: {t.TRANSCRIPT}")
sys.exit(rc)
