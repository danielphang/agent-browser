"""Run only stealth-check/t_abx.py's check_range_thumb (#346), with t_abx's own server, Chrome and helpers.

    ABX_IT_CDP_PORT=9341 ABX_IT_WEB_PORT=8781 ABX_IT_BASE=<dir> uv run --project abx python <this file> <worktree>

Prints t_abx's PASS/FAIL lines and the SUMMARY line; exit 1 if any check failed."""
import importlib.util
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

root = Path(sys.argv[1]).resolve()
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
            urllib.request.urlopen(t.BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    t.check_range_thumb()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
rc = t.exit_code(t.RESULTS)
print(t.summary(t.RESULTS, rc))
print(f"run dir: {t.RUN}")
sys.exit(rc)
