"""Check 63 (#34, a tab the page opens during `wait --text`) repeated with t_abx.py's own commands: open waitpopup.html,
snapshot, click `Open during wait`, wait --text "Opener done", snapshot; pass = that snapshot starts with
`new tab: <base>/waitpopup.html?popup=1`. Throwaway Chrome on CDP 9340, local server on 8790, scratch folder argv[1].
Run from the worktree root: uv run --project abx python <this file> <scratch dir> [repeats]."""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
SCRATCH, N = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 3
CDP, WEB = 9340, 8790
BASE = f"http://127.0.0.1:{WEB}"
PROFILE, HOME = SCRATCH / "profile", SCRATCH / "home"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT="it")
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = ".*?")?(?: \([a-z, ]+\))? \[(e\d+)\]')


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=ROOT)
    print(f"$ abx {' '.join(a)}  [exit {p.returncode}] [{time.time() - t0:.2f}s]\n{p.stdout}", flush=True)
    return p


srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                        str(SCRATCH / "probe.jsonl"), str(WEB)])
try:
    time.sleep(1)
    results = []
    for i in range(N):
        print(f"--- repeat {i + 1} of {N}; load {subprocess.run(['sysctl', '-n', 'vm.loadavg'], capture_output=True, text=True).stdout.strip()}")
        abx("open", BASE + "/waitpopup.html")
        s = abx("snapshot").stdout
        button = next((m[3] for m in map(REF.match, s.splitlines()) if m and m[1] == "button" and m[2] == "Open during wait"), "e0")
        c = abx("click", button)
        w = abx("wait", "--text", "Opener done", "--timeout", "15")
        n = abx("snapshot")
        ok = (c.returncode == w.returncode == n.returncode == 0 and "new tab:" not in c.stdout + w.stdout
              and f"new tab: {BASE}/waitpopup.html?popup=1" in n.stdout)
        results.append(ok)
        print(f"repeat {i + 1}: {'PASS' if ok else 'FAIL'}\n", flush=True)
        for t in json.loads(urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/list", timeout=5).read()):
            if t.get("type") == "page" and "popup=1" in t.get("url", ""):  # back to one tab for the next repeat
                urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/close/{t['id']}", timeout=5).read()
        (HOME / "agents" / "it.json").unlink(missing_ok=True)
    print(f"RESULT: {results.count(False)} of {N} failed")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
