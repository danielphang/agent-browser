"""#290 integration run 1, check 215: `open` of statement.csv after the click saved the file but the server logged no
GET. Does Chrome serve the second fetch from its HTTP cache because stealth-check/server.py sends Last-Modified and no
Cache-Control? Runs the real server.py (from the given checkout) on 8864 and a throwaway Chrome on 9348 (abx-launched,
downloads in the run dir), then `click` the link and `open` the URL, counting the server's GETs per command.

uv run --project abx python evidence/issues/290-download-report/r1-coder/repro/spike_cache.py <server.py> <label>
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
SERVER, LABEL = Path(sys.argv[1]).resolve(), sys.argv[2]
PORT, WEB = 9348, 8864
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.gettempdir()) / "abx-290-cache" / f"{LABEL}-{time.strftime('%H%M%S')}"
PROFILE, HOME, DL = RUN / "profile", RUN / "home", RUN / "downloads"
for d in (PROFILE / "Default", HOME, DL):
    d.mkdir(parents=True, exist_ok=True)
(PROFILE / "Default" / "Preferences").write_text(json.dumps(
    {"download": {"default_directory": str(DL), "prompt_for_download": False}}))
LOG, HDR = RUN / "probe.jsonl", RUN / "headers.jsonl"
LOG.touch()
HDR.touch()
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0",
           ABX_AGENT="cache")


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, timeout=120)
    return p.returncode, p.stdout.strip()


def gets():
    return sum(json.loads(ln)["path"] == "/statement.csv" for ln in HDR.read_text().splitlines())


srv = subprocess.Popen([sys.executable, str(SERVER), str(ROOT / "stealth-check" / "www"), str(LOG), str(WEB), str(HDR)])
try:
    for _ in range(50):
        try:
            with urllib.request.urlopen(BASE + "/statement.csv", timeout=0.5) as r:
                print(f"[{LABEL}] {SERVER} answers /statement.csv with: "
                      f"{ {k: v for k, v in r.headers.items() if k.lower() not in ('date', 'server')} }")
            break
        except OSError:
            time.sleep(0.1)
    base = gets()
    abx("open", BASE + "/dl.html")
    _, s = abx("snapshot")
    ref = re.search(r'"Download statement" \[(e\d+)\]', s).group(1)
    for argv in (("click", ref), ("open", BASE + "/statement.csv")):
        n, files = gets(), set(os.listdir(DL))
        code, out = abx(*argv)
        print(f"[{LABEL}] abx {' '.join(argv)} -> exit {code}; {out.splitlines()[1:2]}; server GETs of /statement.csv "
              f"during it: {gets() - n}; new files: {sorted(set(os.listdir(DL)) - files)}")
    print(f"[{LABEL}] GETs before the commands (the probe above): {base}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
