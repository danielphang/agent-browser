"""r1 verifier for #363: load stealth-check/t_abx.py as a module (its server, throwaway Chrome and helpers), then run
one function of proof.py with it. Not a check of t_abx.py; it prints raw rows.

    ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8881 ABX_IT_BASE=<dir> uv run --project abx python <this file> <worktree> \
        <proof fn> [<abx project dir>]

<abx project dir> replaces t_abx's ABX, so the same reproduction can run main's abx against the branch's fixture."""
import importlib.util
import subprocess
import sys
import time
from pathlib import Path

root, fn = Path(sys.argv[1]).resolve(), sys.argv[2]
abx_dir = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None
sys.argv = ["t_abx.py"]
spec = importlib.util.spec_from_file_location("t_abx", root / "stealth-check" / "t_abx.py")
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
if abx_dir:
    t.ABX = abx_dir
print(f"abx project: {t.ABX}")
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
    pspec = importlib.util.spec_from_file_location("proof", Path(__file__).with_name("proof.py"))
    proof = importlib.util.module_from_spec(pspec)
    pspec.loader.exec_module(proof)
    rc = getattr(proof, fn)(t)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
print(f"run dir: {t.RUN}")
print(f"transcript: {t.TRANSCRIPT}")
sys.exit(rc)
