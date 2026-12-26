"""Does `back` on the branch restore a page from Chrome's back/forward cache as often as on main? vregress.py saw
hist-b restored on main and loaded again (back_forward) on the branch, once. Alternates main and the branch, each trial
on a fresh throwaway Chrome: open hist-a.html, click to hist-b, click to hist-c, `back`, `text`; prints the
`navigation type:` line hist-b shows. Usage: vbfcache.py <main abx> <branch abx> <www> <server.py> <cdp> <web>
<scratch> <trials per build>"""
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

main_abx, branch_abx, www, server, cdp, web, scratch, n = sys.argv[1:9]
assert int(cdp) in (9335, *range(9340, 9350)), cdp
BASE = f"http://127.0.0.1:{web}"
scratch = Path(scratch)
scratch.mkdir(parents=True, exist_ok=True)
srv = subprocess.Popen([sys.executable, server, www, str(scratch / "probe.jsonl"), web, str(scratch / "headers.jsonl")])
try:
    for _ in range(50):
        try:
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open(BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    for i in range(int(n)):
        for name, project in (("main", main_abx), ("branch", branch_abx)):
            d = scratch / f"{name}{i}"
            env = dict(os.environ, ABX_PORT=cdp, ABX_PROFILE=str(d / "profile"), ABX_HOME=str(d / "home"),
                       ABX_PACE="0", ABX_AGENT="bf")

            def abx(*argv):
                return subprocess.run(["uv", "run", "--project", project, "abx", *argv], env=env,
                                      capture_output=True, text=True, timeout=120)

            def ref(out, name):
                m = re.search(rf'- link "{name}"(?: \([a-z, ]+\))? \[(e\d+)\]', out)
                return m.group(1) if m else "e0"
            try:
                abx("open", f"{BASE}/hist-a.html")
                abx("click", ref(abx("snapshot").stdout, "Next: History B"))
                abx("click", ref(abx("snapshot").stdout, "Next: History C"))
                b = abx("back")
                t = abx("text")
                nav = re.findall(r"navigation type: .*", t.stdout)
                print(f"trial {i} {name:6} back exit={b.returncode} {b.stdout.strip().splitlines()[-1:]} {nav}",
                      flush=True)
            finally:
                subprocess.run(["pkill", "-f", f"user-data-dir={d / 'profile'}"], capture_output=True)
                time.sleep(1)
                subprocess.run(["pkill", "-9", "-f", f"user-data-dir={d / 'profile'}"], capture_output=True)
finally:
    srv.terminate()
