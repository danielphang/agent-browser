"""#166 verifier reproduction: real abx commands on a throwaway Chrome (port 9335, scratch profile and ABX_HOME,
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
WWW = Path(__file__).resolve().parent / "www"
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
    h = scenario("S1 Done-when: [::1] block page (paced), open then snapshot")
    abx(h, "open", f"{V6URL}/challenge.html")
    _, _, m = abx(h, "snapshot")
    print(f"  RESULT S1 mult={m} (Done-when wants 2.0)")

    h = scenario("S2 127.0.0.1 block page (pace_skipped), open then snapshot")
    abx(h, "open", f"{V4URL}/challenge.html")
    _, _, m = abx(h, "snapshot")
    print(f"  RESULT S2 mult={m} (Done-when wants 1.0: None means pacing.json holds no mult)")

    h = scenario("S3 ABX_PACE=0 on [::1] block page, open then snapshot")
    abx(h, "open", f"{V6URL}/challenge.html", ABX_PACE="0")
    _, _, m = abx(h, "snapshot", ABX_PACE="0")
    print(f"  RESULT S3 mult={m} (want 1.0/None)")

    h = scenario("S4 new document: [::1] block page opened twice (second open = new document), then snapshot")
    abx(h, "open", f"{V6URL}/challenge.html")
    abx(h, "open", f"{V6URL}/challenge.html?again")
    _, _, m = abx(h, "snapshot")
    print(f"  RESULT S4 mult={m} (two documents: want 4.0)")

    h = scenario("S5 one document challenged twice (SPA-style, title set by script), solved in between")
    abx(h, "open", f"{V6URL}/rechallenge.html")
    _, out, _ = abx(h, "snapshot")
    abx(h, "click", ref(out, "Checkout"))
    time.sleep(5)  # the page's 4 s timer stands in for the user solving it
    _, out2, _ = abx(h, "snapshot")
    print("    snapshot body: " + " | ".join(l for l in out2.splitlines() if "button" in l or "Checkout" in l))
    code, _, m = abx(h, "click", (re.search(r'"Checkout" \[(e\d+)\]', out2) or re.search(r'"Checkout" \[(e\d+)\]', out)).group(1))
    print(f"  RESULT S5 second challenge exit={code} mult={m} (main's rule 'challenge seen -> x2' gives 4.0)")
finally:
    for s in servers:
        s.shutdown()
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    print(f"\nfinished {time.strftime('%Y-%m-%d %H:%M:%S')}; Chrome on {PORT_CDP} with {PROFILE} killed")
