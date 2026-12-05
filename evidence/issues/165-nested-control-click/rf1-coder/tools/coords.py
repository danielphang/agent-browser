"""usage: coords.py <abx project> <www dir> <out file>: `abx click` at fractional points on coords.html in a throwaway
Chrome, then read back the coordinates the page's pointer and mouse events carried (via abx eval in abx's world? no:
via the page's own log rendered by `abx text`)."""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ABX, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
RUN = Path(tempfile.mkdtemp(prefix="c165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT="9343", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="c165")


def abx(*a):
    return subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                          timeout=120)


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), "8793"])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8793/coords.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    abx("open", "http://127.0.0.1:8793/coords.html?tag=c165")
    for pt in ["120.37,140.81", "200.62,180.29"]:
        print(pt, abx("click", pt).stdout.splitlines()[:1], flush=True)
    time.sleep(0.5)
    p = abx("text")
    OUT.write_text(p.stdout + p.stderr)
    print(p.returncode, (p.stdout + p.stderr)[:3000])
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
