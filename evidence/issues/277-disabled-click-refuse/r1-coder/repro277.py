import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(sys.argv[1])
CDP, WEB = 9337, 8781
RUN = Path(tempfile.mkdtemp(prefix="repro277-"))
LOG, HDR = RUN / "probe.jsonl", RUN / "headers.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"),
           ABX_PACE="0", ABX_AGENT="repro")
BASE = f"http://127.0.0.1:{WEB}"
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"), str(LOG),
                        str(WEB), str(HDR)])


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=ROOT)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def probe(page):
    rows = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r.get("page", "").endswith(page)]
    if not rows:
        return None
    r = max(rows, key=lambda r: r["wall"])
    return {"mmEv": r["x"]["mmEv"], "clicks": [(c["el"], c["clicked"]) for c in r["x"]["clicks"]], "ev": r["ev"]}


try:
    for _ in range(50):
        try:
            urllib.request.urlopen(BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    abx("open", BASE + "/disabled.html?tag=dis")
    s = abx("snapshot").stdout
    ref = lambda role, name: re.search(rf'- {role} "{name}".*\[(e\d+)\]', s).group(1)
    for role, name in [("button", "Continue"), ("checkbox", "Opt"), ("button", "Add cart")]:
        abx("click", ref(role, name))
        time.sleep(1.2)
        print("probe disabled.html:", probe("disabled.html"), "\n", flush=True)
    abx("hover", ref("button", "Continue"))
    time.sleep(1.2)
    print("probe disabled.html:", probe("disabled.html"), "\n", flush=True)
    abx("click", ref("link", "Next step"))
    time.sleep(1.2)
    print("probe page2.html:", probe("page2.html"), flush=True)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
