"""Runs only t_abx.py's check_spinner (#348) against its own throwaway Chrome and server, for a quick first look before
the full integration run. Usage: uv run --project abx python <this> <worktree> <out dir>."""
import shutil
import subprocess
import sys
import time
from pathlib import Path

root, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.argv = ["t_abx.py"]
sys.path.insert(0, str(root / "stealth-check"))
import t_abx as T  # noqa: E402

srv = subprocess.Popen([sys.executable, str(T.SC / "server.py"), str(T.SC / "www"), str(T.LOG), str(T.WEB_PORT),
                        str(T.HDRLOG)])
try:
    for _ in range(50):
        try:
            T.DIRECT.open(T.BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    T.PRE_FRONT.update(zip(("pid", "bundle"), T.chrome.frontmost()))
    r = T.abx("open", T.BASE + "/index.html?tag=it")
    print("open:", r.code, r.line1, flush=True)
    T.check_spinner()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={T.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={T.PROFILE}"], capture_output=True)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(T.TRANSCRIPT, out / "transcript.txt")
    shutil.copy(T.LOG, out / "probe-abx.jsonl")
    print(f"run dir: {T.RUN}")
