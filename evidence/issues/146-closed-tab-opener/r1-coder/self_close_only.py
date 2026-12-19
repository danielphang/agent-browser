"""Run only t_abx.py's check_self_close (#146 checks 131/132) against a throwaway Chrome on 9335 and the probe server.
usage (from the worktree root): uv run --project abx python evidence/issues/146-closed-tab-opener/r1-coder/self_close_only.py"""
import importlib.util
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[4] / "stealth-check" / "t_abx.py"
sys.argv = [str(HARNESS)]
spec = importlib.util.spec_from_file_location("t_abx_self_close", HARNESS)
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)

assert not t.port_open(t.CDP_PORT) and not t.port_open(t.WEB_PORT), "integration ports busy"
srv = subprocess.Popen([sys.executable, str(t.SC / "server.py"), str(t.SC / "www"), str(t.LOG), str(t.WEB_PORT),
                        str(t.HDRLOG)])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(t.BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    t.check_self_close()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
    print(f"transcript: {t.TRANSCRIPT}")
    print(t.TRANSCRIPT.read_text())
rc = t.exit_code(t.RESULTS)
print(t.summary(t.RESULTS, rc))
sys.exit(rc)
