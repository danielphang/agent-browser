"""#461 verifier r1: one abx build through the kept behaviour and the removed commands on main's local pages, for a
main-vs-branch comparison. Written independently of r1-coder/regress.py; it adds what that script leaves out: `back`
from the middle of a history that has newer entries, `back` at the root tab's oldest entry, `wait --text` that only a
frame satisfies, a stale `wait --ref`, `snapshot --all` and `--find` on the sorted table, the usage errors of `wait`,
the `--help` text, and the action-log row of each command.

Usage: vregress.py <abx project dir> <www dir> <server.py> <cdp port> <web port> <scratch dir> <out .jsonl>
Starts server.py on 127.0.0.1:<web port>; the first `abx open` launches a throwaway Chrome on <cdp port> with a profile
in <scratch dir>. Kills both at the end. One JSON line per command (step, argv, exit, stdout, stderr, secs), then one
line {"actions": [...]} with the action log's rows."""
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
assert int(cdp) in (9335, *range(9340, 9350)), cdp
BASE = f"http://127.0.0.1:{web}"
ENV = dict(os.environ, ABX_PORT=cdp, ABX_PROFILE=str(scratch / "profile"), ABX_HOME=str(scratch / "home"),
           ABX_PACE="0", ABX_AGENT="vreg")
rows = []


def abx(step, *argv):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", project, "abx", *argv], env=ENV, capture_output=True, text=True,
                       timeout=180)
    rows.append({"step": step, "argv": list(argv), "exit": p.returncode, "stdout": p.stdout, "stderr": p.stderr,
                 "secs": round(time.time() - t0, 2)})
    return p.stdout


def ref(outline, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}"(?: = ".*?")?(?: \([a-z0-9, -]+\))? \[(f?\d*e\d+)\]', outline,
                  re.M)
    return m.group(1) if m else "e0"


srv = subprocess.Popen([sys.executable, server, www, str(scratch / "probe.jsonl"), web, str(scratch / "headers.jsonl")])
try:
    for _ in range(50):
        try:
            urllib.request.build_opener(urllib.request.ProxyHandler({})).open(BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)

    # usage and help (no Chrome)
    abx("usage", "--help")
    abx("usage", "wait", "--help")
    abx("usage", "wait")
    abx("usage", "wait", "--ref", "e1")
    abx("usage", "wait", "--state", "enabled")
    abx("usage", "wait", "--text", "x", "--ref", "e1")
    abx("usage", "wait", "--text", "x", "--gone", "y")
    abx("usage", "back", "extra")

    # back from the middle of a history with newer entries, then at the root tab's oldest entry
    abx("back-hist", "open", f"{BASE}/hist-a.html")
    s = abx("back-hist", "snapshot")
    abx("back-hist", "click", ref(s, "link", "Next: History B"))
    s = abx("back-hist", "snapshot")
    abx("back-hist", "click", ref(s, "link", "Next: History C"))
    abx("back-hist", "back")
    abx("back-hist", "text")
    abx("back-hist", "back")
    abx("back-hist", "text")
    abx("back-hist", "back")  # hist-a is the oldest entry of the agent's own tab (about:blank before it is not kept)
    abx("back-hist", "snapshot")

    # back out of a tab a link opened, twice in a row (chain.html opens each next page in a new tab)
    abx("back-tab", "open", f"{BASE}/chain.html?n=1")
    s = abx("back-tab", "snapshot")
    abx("back-tab", "click", ref(s, "link", "Next tab"))
    s = abx("back-tab", "snapshot")
    abx("back-tab", "click", ref(s, "link", "Next tab"))
    abx("back-tab", "back")
    abx("back-tab", "back")
    abx("back-tab", "snapshot")

    # wait --text on the page, in a frame that draws its line late, and a timeout
    abx("wait-text", "open", f"{BASE}/frames.html?late=2500")
    abx("wait-text", "wait", "--text", "same tee times loaded")
    abx("wait-text", "wait", "--text", "Top button")
    abx("wait-text", "wait", "--text", "never shown", "--timeout", "2")

    # wait --gone
    abx("wait-gone", "open", f"{BASE}/spinner.html")
    s = abx("wait-gone", "snapshot")
    abx("wait-gone", "click", ref(s, "button", "Search"))
    abx("wait-gone", "wait", "--gone", "Searching…")
    abx("wait-gone", "wait", "--gone", "Flights from SFO", "--timeout", "2")
    abx("wait-gone", "wait", "--gone", "not on the page")

    # wait --ref --state, its timeout, and a stale ref after a reload
    abx("wait-state", "open", f"{BASE}/waitstate.html")
    s = abx("wait-state", "snapshot")
    go, details = ref(s, "button", "Continue"), ref(s, "button", "Fare details")
    abx("wait-state", "wait", "--ref", go, "--state", "disabled")
    abx("wait-state", "wait", "--ref", go, "--state", "enabled")
    abx("wait-state", "click", details)
    abx("wait-state", "wait", "--ref", details, "--state", "expanded")
    abx("wait-state", "wait", "--ref", details, "--state", "collapsed", "--timeout", "2")
    abx("wait-state", "open", f"{BASE}/waitstate.html")
    abx("wait-state", "wait", "--ref", go, "--state", "enabled")

    # snapshot on the sortable table: default, --all and --find, before and after clicks on Points
    abx("table", "open", f"{BASE}/table.html")
    s = abx("table", "snapshot")
    points = ref(s, "button", "Points")
    abx("table", "click", points)
    abx("table", "snapshot")
    abx("table", "snapshot", "--all", "--find", "Points")
    abx("table", "snapshot", "--find", "Goals")
    abx("table", "text")
    abx("table", "click", points)
    abx("table", "snapshot", "--find", "Points")
    abx("table", "text")
    abx("table-form", "open", f"{BASE}/table.html?form=shadowRoot,shadowRoot&sort=points")
    abx("table-form", "snapshot", "--find", "Points")
    abx("table-form", "open", f"{BASE}/table.html?form=parentNode&sort=points")
    abx("table-form", "snapshot", "--find", "Points")

    # removed on the branch
    abx("removed", "open", f"{BASE}/hist-a.html")
    s = abx("removed", "snapshot")
    abx("removed", "click", ref(s, "link", "Next: History B"))
    abx("removed", "back")
    abx("removed", "forward")
    abx("removed", "tabs")
    abx("removed", "wait", "--url", "hist-b", "--timeout", "2")
    abx("removed", "open", f"{BASE}/waitstate.html")
    s = abx("removed", "snapshot")
    abx("removed", "wait", "--ref", ref(s, "textbox", "From"), "--value", "SFO", "--timeout", "6")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
    actions = [json.loads(l) for f in sorted((scratch / "home" / "runs").glob("*/actions.jsonl"))
               for l in f.read_text().splitlines() if l.strip()]
    Path(out).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
                         + json.dumps({"actions": actions}, ensure_ascii=False) + "\n")
    print(f"{len(rows)} commands, {len(actions)} action-log rows -> {out}")
