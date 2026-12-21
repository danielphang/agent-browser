"""#327 rf1 coder: r1-coder/it_subset.py, plus ABX_CODE=<abx project dir> to run the checks against another copy of abx
(main's, exported to a scratch folder) instead of the worktree's. Run only the named check functions of stealth-check/t_abx.py, with the full run's throwaway Chrome on 9335, probe
server, ENV and abx runner, after its first `abx open`. For a red, then green, run of one new check without the 16-minute
full run; the full run stays the integration check. From the worktree root:

    uv run --project abx python evidence/issues/327-plain-scroll-wheel-point/rf1-coder/it_subset.py check_plain_scroll_layouts
"""
import importlib.util
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

names = sys.argv[1:]
sys.argv = [str(Path.cwd() / "stealth-check" / "t_abx.py")]
spec = importlib.util.spec_from_file_location("t_abx", sys.argv[0])
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
if os.environ.get("ABX_CODE"):
    t.ABX = Path(os.environ["ABX_CODE"])
    print(f"abx code: {t.ABX}", flush=True)
if t.port_open(t.CDP_PORT) or t.port_open(t.WEB_PORT):
    sys.exit(f"SETUP ERROR: port {t.CDP_PORT} or {t.WEB_PORT} already in use")
srv = subprocess.Popen([sys.executable, str(t.SC / "server.py"), str(t.SC / "www"), str(t.LOG), str(t.WEB_PORT),
                        str(t.HDRLOG)])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(t.BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    o = t.abx("open", t.BASE + "/index.html")
    print(f"open: exit={o.code} {o.line1}", flush=True)
    for name in names:
        getattr(t, name)()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
rc = t.exit_code(t.RESULTS)
print(t.summary(t.RESULTS, rc))
print(f"run dir: {t.RUN}")
sys.exit(rc)
