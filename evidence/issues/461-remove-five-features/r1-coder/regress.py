"""#461 regression run: the same abx commands on the same local pages with one abx build, for a main-vs-branch
comparison of what the PR keeps (back, wait --text, wait --gone, wait --ref --state, snapshot on a sortable table)
and of what it removes (forward, tabs, wait --url, wait --ref --value, the sorted mark).

Usage: regress.py <abx project dir> <www dir> <server.py> <cdp port> <web port> <scratch dir> <out .jsonl>
Starts server.py on 127.0.0.1:<web port> and lets the first `abx open` launch a throwaway Chrome on <cdp port> with a
profile in <scratch dir>; kills both at the end. One JSON line per command: step, argv, exit, stdout, stderr, secs."""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

project, www, server, cdp, web, scratch, out = sys.argv[1:8]
scratch = Path(scratch)
for d in ("profile", "home"):
    (scratch / d).mkdir(parents=True, exist_ok=True)
assert int(cdp) not in (9222, 9333, 9334), cdp
BASE = f"http://127.0.0.1:{web}"
ENV = dict(os.environ, ABX_PORT=cdp, ABX_PROFILE=str(scratch / "profile"), ABX_HOME=str(scratch / "home"),
           ABX_PACE="0", ABX_AGENT="reg")
rows = []


def abx(step, *argv):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", project, "abx", *argv], env=ENV, capture_output=True, text=True,
                       timeout=180)
    rows.append({"step": step, "argv": list(argv), "exit": p.returncode, "stdout": p.stdout, "stderr": p.stderr,
                 "secs": round(time.time() - t0, 2)})
    return p.stdout


def ref(outline, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}"(?: = ".*?")?(?: \([a-z, ]+\))? \[(f?\d*e\d+)\]', outline, re.M)
    return m.group(1) if m else "e0"


srv = subprocess.Popen([sys.executable, server, www, str(scratch / "probe.jsonl"), web, str(scratch / "headers.jsonl")])
try:
    for _ in range(50):
        try:
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open(BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)

    # back: a page in the tab's history, then a tab a link opened (closed back to its opener)
    abx("back", "open", f"{BASE}/hist-a.html")
    s = abx("back", "snapshot")
    abx("back", "click", ref(s, "link", "Next: History B"))
    abx("back", "back")
    abx("back", "text")
    abx("back-tab", "open", f"{BASE}/tabsjourney.html")
    s = abx("back-tab", "snapshot")
    abx("back-tab", "click", ref(s, "link", "View deal"))
    abx("back-tab", "back")
    abx("back-tab", "back")  # the agent's own tab: back to hist-a.html, the page before tabsjourney.html

    # wait --text: tabsdetail.html?id=2 draws its price 5 s after load
    abx("wait-text", "open", f"{BASE}/tabsdetail.html?id=2")
    abx("wait-text", "wait", "--text", "per night")
    abx("wait-text", "wait", "--text", "no such words", "--timeout", "2")

    # wait --gone: spinner.html's overlay shows for 3 to 8 s after Search
    abx("wait-gone", "open", f"{BASE}/spinner.html")
    s = abx("wait-gone", "snapshot")
    abx("wait-gone", "click", ref(s, "button", "Search"))
    abx("wait-gone", "wait", "--gone", "Searching…")
    abx("wait-gone", "wait", "--gone", "Flights from SFO", "--timeout", "2")

    # wait --ref --state: waitstate.html enables Continue 5 s after load, expands Fare details 4 s after its click
    abx("wait-state", "open", f"{BASE}/waitstate.html")
    s = abx("wait-state", "snapshot")
    go, details = ref(s, "button", "Continue"), ref(s, "button", "Fare details")
    abx("wait-state", "wait", "--ref", go, "--state", "enabled")
    abx("wait-state", "click", details)
    abx("wait-state", "wait", "--ref", details, "--state", "expanded")
    abx("wait-state", "wait", "--ref", details, "--state", "collapsed", "--timeout", "2")
    abx("wait-state", "wait", "--ref", go)

    # snapshot on a sortable table: before any click, after one click on Points, after a second
    abx("table", "open", f"{BASE}/table.html")
    s = abx("table", "snapshot")
    points = ref(s, "button", "Points")
    abx("table", "click", points)
    abx("table", "snapshot")
    abx("table", "text")
    abx("table", "click", points)
    abx("table", "snapshot")
    abx("table", "text")
    abx("table-form", "open", f"{BASE}/table.html?form=parentNode&sort=points")
    abx("table-form", "snapshot")

    # removed on the branch: forward, tabs, wait --url, wait --ref --value
    abx("removed", "open", f"{BASE}/hist-a.html")
    s = abx("removed", "snapshot")
    abx("removed", "click", ref(s, "link", "Next: History B"))
    abx("removed", "back")
    abx("removed", "forward")
    abx("removed", "tabs")
    abx("removed", "wait", "--url", "hist-b", "--timeout", "2")
    s = abx("removed", "open", f"{BASE}/waitstate.html")
    s = abx("removed", "snapshot")
    abx("removed", "wait", "--ref", ref(s, "textbox", "From"), "--value", "SFO", "--timeout", "6")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
    Path(out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"{len(rows)} commands -> {out}")
