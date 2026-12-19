"""#233 reproduction, main vs branch: abx after Chrome activates a prerendered page in the agent tab.

Throwaway headless Chrome (fresh profile, free port) and stealth-check/server.py on a free port serving the worktree's
stealth-check/www; never 9222/9335/8771 or a real profile. Usage:

    python3 e2e.py <abx project dir> <www dir> [--no-back]

Prints each abx command with its exit code, time and output, then the tab's target id against its main frame id (test
code: raw CDP through the project's abx.cdp), then the action log rows.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PROJ, WWW = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
SERVER = WWW.parent / "server.py"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORT, WPORT = free_port(), free_port()
assert PORT not in (9222, 9335) and WPORT != 8771
RUN = Path(tempfile.mkdtemp(prefix="abx-233-"))
BASE = f"http://127.0.0.1:{WPORT}"
ENV = dict(os.environ, ABX_HOME=str(RUN / "home"), ABX_PORT=str(PORT), ABX_PACE="0")

srv = subprocess.Popen([sys.executable, str(SERVER), str(WWW), str(RUN / "probe.jsonl"), str(WPORT),
                        str(RUN / "headers.jsonl")])
chrome = subprocess.Popen([CHROME, "--headless=new", f"--user-data-dir={RUN / 'prof'}", f"--remote-debugging-port={PORT}",
                           "--remote-debugging-address=127.0.0.1", "--no-first-run", "--no-default-browser-check",
                           "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(3)


def abx(*argv):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--no-sync", "--project", str(PROJ), "abx", *argv], env=ENV, capture_output=True,
                       text=True, timeout=180)
    print(f"$ abx {' '.join(argv)}\n{p.stdout.rstrip()}\n[exit {p.returncode} after {time.time() - t0:.1f} s]",
          flush=True)
    return p.stdout


def ref(out, role, name):
    m = re.search(rf'- {role} "{re.escape(name)}".* \[(e\d+)\]', out)
    return m.group(1) if m else "e0"


try:
    print(f"abx project {PROJ}; {subprocess.run([CHROME, '--version'], capture_output=True, text=True).stdout.strip()}")
    abx("open", BASE + "/prerender.html")
    abx("click", ref(abx("snapshot"), "button", "Search"))
    print("(harness sleeps 8 s: the page goes to the results 4 s after the click, while no abx command runs)",
          flush=True)
    time.sleep(8)
    abx("click", ref(abx("snapshot"), "link", "First result"))
    abx("text")
    s = abx("snapshot")
    abx("click", ref(s, "button", "Save"))
    abx("text")
    if "--no-back" not in sys.argv:
        abx("back")
        abx("snapshot")
    abx("open", BASE + "/page2.html?tag=after-prerender")
    abx("text")
    tid = json.loads((RUN / "home" / "agents" / "main.json").read_text())["targetId"]
    print("--- target id vs main frame id (test code, raw CDP):", flush=True)
    subprocess.run(["uv", "run", "--no-sync", "--project", str(PROJ), "python", str(Path(__file__).with_name("frameid.py")),
                    str(PORT), tid], env=ENV)
    print("--- server GETs:")
    for line in (RUN / "headers.jsonl").read_text().splitlines():
        rec = json.loads(line)
        purpose = next((v for k, v in rec["headers"] if k.lower() == "sec-purpose"), "")
        print(f"  {rec['path']}" + (f"  (Sec-Purpose: {purpose})" if purpose else ""))
    print("--- action log:")
    for f in sorted((RUN / "home" / "runs").glob("*/actions.jsonl")):
        for line in f.read_text().splitlines():
            r = json.loads(line)
            print(f"  {r['command']:9s} {r['duration_s']:7.2f}s {r['result']!r:40s} url={r['url']!r} domain={r['domain']!r}")
finally:
    chrome.kill()
    srv.kill()
    chrome.wait()
    shutil.rmtree(RUN, ignore_errors=True)
