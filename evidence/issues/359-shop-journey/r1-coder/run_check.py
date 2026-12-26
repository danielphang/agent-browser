"""Run one stealth-check/t_abx.py check function with t_abx's own server, Chrome and helpers.

    ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8881 ABX_IT_BASE=<dir> uv run --project abx python <this file> <worktree> <fn>

<fn> is a t_abx.py function, or `file.py:func` for a function in another file that takes the t_abx module.

Prints t_abx's PASS/FAIL lines and the SUMMARY line; exit 1 if any check failed. Adapted from
evidence/issues/346-range-thumb-click/r1-coder/run_range_check.py; copied from evidence/issues/362-wizard-journey/r1-coder/run_check.py, which came from evidence/issues/363-settings-saved-message/r1-coder/run_check.py by way of
evidence/issues/358-popup-calendar/r1-coder/run_check.py."""
import importlib.util
import subprocess
import sys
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
    if ":" in fn:
        path, name = fn.split(":")
        mspec = importlib.util.spec_from_file_location("extra", path)
        extra = importlib.util.module_from_spec(mspec)
        mspec.loader.exec_module(extra)
        getattr(extra, name)(t)
    else:
        getattr(t, fn)()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
rc = t.exit_code(t.RESULTS)
print(t.summary(t.RESULTS, rc))
print(f"run dir: {t.RUN}")
print(f"transcript: {t.TRANSCRIPT}")
sys.exit(rc)
