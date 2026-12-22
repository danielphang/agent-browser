"""Runs one t_abx.py check function (by name) against its own throwaway Chrome and server, as t_abx.py's main() does
for the whole run. Usage: uv run --project <root>/abx python <this> <root> <out dir> <check function name>."""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

root, out, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
sys.argv = ["t_abx.py"]
sys.path.insert(0, str(root / "stealth-check"))
import t_abx as T  # noqa: E402

print(f"t_abx from {T.__file__}", flush=True)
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
    getattr(T, name)()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={T.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={T.PROFILE}"], capture_output=True)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(T.TRANSCRIPT, out / "transcript.txt")
    shutil.copy(T.HDRLOG, out / "headers.jsonl")
    (out / "results.json").write_text(json.dumps(T.RESULTS, indent=1))
    print(f"run dir: {T.RUN}")
