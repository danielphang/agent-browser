"""#166 r2 verifier probe S6 (frame challenge seen by snapshot only, an act in between). Same harness as r1-verifier/repro.py; usage: probe-frame.py <code root> <label> <www dir>.

#166 verifier reproduction: real abx commands on a throwaway Chrome (port 9335, scratch profile and ABX_HOME,
pacing ON unless a scenario sets ABX_PACE) against local pages served from ./www on [::1] and 127.0.0.1.

Usage: python3 repro.py <code root (has abx/)> <label>
Prints every command, its exit code, its first stdout lines and pacing.json's "mult" after it."""
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT, LABEL = Path(sys.argv[1]).resolve(), sys.argv[2]
WWW = Path(sys.argv[3]).resolve()
PORT_CDP, PORT_WEB = 9335, 8781
assert PORT_CDP not in (9222, 9333, 9334)
SCRATCH = Path(tempfile.mkdtemp(prefix=f"abx-166-{LABEL}-"))
PROFILE = SCRATCH / "profile"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class V6(http.server.ThreadingHTTPServer):
    address_family = __import__("socket").AF_INET6


servers = [V6(("::1", PORT_WEB), functools.partial(Quiet, directory=str(WWW))),
           http.server.ThreadingHTTPServer(("127.0.0.1", PORT_WEB), functools.partial(Quiet, directory=str(WWW)))]
for s in servers:
    threading.Thread(target=s.serve_forever, daemon=True).start()


def env_for(home, **extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
    env.update(ABX_PORT=str(PORT_CDP), ABX_PROFILE=str(PROFILE), ABX_HOME=str(home), ABX_AGENT="vf", **extra)
    return env


def mult(home):
    p = home / "pacing.json"
    return json.loads(p.read_text()).get("mult") if p.exists() else None


def abx(home, *argv, **extra):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *argv], env=env_for(home, **extra),
                       capture_output=True, text=True, timeout=180, cwd=ROOT)
    m = mult(home)
    head = [l for l in p.stdout.splitlines() if l.startswith(("ok", "error", "challenge", "url="))][:3]
    print(f"  $ abx {' '.join(argv)}{'   ' + str(extra) if extra else ''}\n"
          f"    exit={p.returncode} {time.time() - t0:.1f}s pacing.json mult={m}\n    " + "\n    ".join(head))
    if p.stderr.strip():
        print("    stderr: " + p.stderr.strip().replace("\n", "\n    stderr: ")[:600])
    return p.returncode, p.stdout, m


def ref(out, name):
    return re.search(rf'"{name}" \[(e\d+)\]', out).group(1)


def scenario(title):
    home = SCRATCH / re.sub(r"\W+", "-", title)[:40]
    home.mkdir(parents=True)
    print(f"\n== {title}\n   ABX_HOME={home}")
    return home


V6URL, V4URL = f"http://[::1]:{PORT_WEB}", f"http://127.0.0.1:{PORT_WEB}"
print(f"code root: {ROOT} ({LABEL}) git: {subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip() or 'n/a (archive)'}")
print(f"started {time.strftime('%Y-%m-%d %H:%M:%S')}")
try:
    h = scenario("S6 captcha frame inside a cross-site iframe on a paced [::1] page; snapshot, act, snapshot")
    abx(h, "open", f"{V6URL}/frames.html?captcha=1")
    time.sleep(2)
    _, out, _ = abx(h, "snapshot")
    abx(h, "click", ref(out, "Top button"))
    code, _, m = abx(h, "snapshot")
    print(f"  RESULT S6 second snapshot exit={code} mult={m} (the frame check never left the page)")
finally:
    for s in servers:
        s.shutdown()
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    print(f"\nfinished {time.strftime('%Y-%m-%d %H:%M:%S')}; Chrome on {PORT_CDP} with {PROFILE} killed")
