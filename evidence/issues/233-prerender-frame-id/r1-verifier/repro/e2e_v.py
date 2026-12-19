"""#233 r1 verifier: abx on a page Chrome prerendered and then showed in the agent tab, main vs branch, for the acts
the r1 tests do not reach (type, hover + scroll of a pane, a click in an iframe, a far click that wheels, wait, open
with no back), plus a control that opens the same page directly (never prerendered).

Throwaway headless Chrome (fresh profile, free port) and stealth-check/server.py on a free port serving a temp copy of
stealth-check/www plus repro/www; never 9222/9335/8771 or a real profile. Usage:

    python3 e2e_v.py <abx project dir> <stealth-check dir> [--control]

Every abx command runs through trace_abx.py, which logs each CDP call; the trace is summarised per command.
"""
import collections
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

PROJ, SC = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
HERE = Path(__file__).resolve().parent
CONTROL = "--control" in sys.argv
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORT, WPORT = free_port(), free_port()
assert PORT not in (9222, 9335) and WPORT not in (8771, 9222, 9335)
RUN = Path(tempfile.mkdtemp(prefix="abx-233v-"))
WWW = RUN / "www"
shutil.copytree(SC / "www", WWW)
for f in (HERE / "www").iterdir():
    shutil.copy(f, WWW / f.name)
BASE = f"http://127.0.0.1:{WPORT}"
TRACE = RUN / "trace.jsonl"
ENV = dict(os.environ, ABX_HOME=str(RUN / "home"), ABX_PORT=str(PORT), ABX_PACE="0", ABX_TRACE=str(TRACE))

srv = subprocess.Popen([sys.executable, str(SC / "server.py"), str(WWW), str(RUN / "probe.jsonl"), str(WPORT),
                        str(RUN / "headers.jsonl")])
chrome = subprocess.Popen([CHROME, "--headless=new", f"--user-data-dir={RUN / 'prof'}", f"--remote-debugging-port={PORT}",
                           "--remote-debugging-address=127.0.0.1", "--no-first-run", "--no-default-browser-check",
                           "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(3)
N = [0]


def abx(*argv):
    N[0] += 1
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--no-sync", "--project", str(PROJ), "python", str(HERE / "trace_abx.py"), *argv],
                       env=ENV, capture_output=True, text=True, timeout=180)
    print(f"[{N[0]}] $ abx {' '.join(argv)}\n{p.stdout.rstrip()}\n{p.stderr.rstrip()[-400:]}"
          f"[exit {p.returncode} after {time.time() - t0:.1f} s]", flush=True)
    with open(TRACE, "a") as f:
        f.write(json.dumps({"mark": N[0], "argv": argv}) + "\n")
    return p.stdout


def ref(out, role, name):
    m = re.search(rf'- {role} "{re.escape(name)}".*? \[((?:f\d+)?e\d+)\]', out)
    return m.group(1) if m else "e0"


try:
    print(f"abx project {PROJ}; {subprocess.run([CHROME, '--version'], capture_output=True, text=True).stdout.strip()}; "
          f"{'CONTROL: v-detail.html opened directly' if CONTROL else 'prerender path'}")
    if CONTROL:
        abx("open", BASE + "/v-detail.html")
    else:
        abx("open", BASE + "/v-start.html")
        abx("click", ref(abx("snapshot"), "button", "Search"))
        print("(harness sleeps 8 s: v-start goes to v-list 4 s after the click, while no abx command runs)", flush=True)
        time.sleep(8)
        abx("click", ref(abx("snapshot"), "link", "Open detail"))
    abx("text")
    s = abx("snapshot")
    abx("type", ref(s, "textbox", "Name"), "hello")
    abx("hover", ref(s, "button", "Row 2"))
    abx("scroll", "down", "300")
    s = abx("snapshot")
    abx("click", ref(s, "button", "inner frame button"))
    abx("click", ref(s, "button", "Far"))
    abx("wait", "--text", "far clicked", "--timeout", "5")
    abx("text")
    abx("open", BASE + "/page2.html?tag=after-v")
    abx("text")
    tid = json.loads((RUN / "home" / "agents" / "main.json").read_text())["targetId"]
    print("--- target id vs main frame id (test code, raw CDP):", flush=True)
    subprocess.run(["uv", "run", "--no-sync", "--project", str(PROJ), "python",
                    str(HERE.parent.parent / "r1-coder" / "repro" / "frameid.py"), str(PORT), tid], env=ENV)
    print("--- server GETs:")
    for line in (RUN / "headers.jsonl").read_text().splitlines():
        rec = json.loads(line)
        purpose = next((v for k, v in rec["headers"] if k.lower() == "sec-purpose"), "")
        print(f"  {rec['path']}" + (f"  (Sec-Purpose: {purpose})" if purpose else ""))
    print("--- probe flags posted by pages (last record per page):")
    last = {}
    for line in (RUN / "probe.jsonl").read_text().splitlines() if (RUN / "probe.jsonl").exists() else []:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        keys = {k: r[k] for k in ("webdriver", "cdpEver", "untrustedInput") if k in r}
        last[r.get("url") or r.get("href") or r.get("page") or "?"] = keys or str(r)[:160]
    for k, v in last.items():
        print(f"  {k}: {v}")
    print("--- CDP calls per command (trace): getFrameTree count, createIsolatedWorld errors, all errors")
    rows, cur = collections.OrderedDict(), collections.Counter()
    errs = []
    for line in TRACE.read_text().splitlines():
        r = json.loads(line)
        if "mark" in r:
            print(f"  [{r['mark']}] {' '.join(r['argv'])[:60]:60s} getFrameTree={cur['Page.getFrameTree']} "
                  f"createIsolatedWorld={cur['Page.createIsolatedWorld']} cIW-errors={cur['cIW-err']} errors={errs}")
            cur, errs = collections.Counter(), []
            continue
        cur[r["method"]] += 1
        if "error" in r:
            errs.append(f"{r['method']}: {r['error'][:60]}")
            if r["method"] == "Page.createIsolatedWorld":
                cur["cIW-err"] += 1
    print("--- distinct CDP methods sent:", sorted({json.loads(l).get("method") for l in TRACE.read_text().splitlines()} - {None}))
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
