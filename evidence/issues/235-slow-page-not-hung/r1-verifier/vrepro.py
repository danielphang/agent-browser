"""#235 r1 verifier: the issue's Done-when flow plus paths the unit tests and t_abx do not cover, through the real CLI on
local pages, once per abx tree (main and branch), so the two runs compare row by row.

Usage: python3 vrepro.py <abx project dir> <label> <out.jsonl> [segments]
segments (comma list, default all): issue, jsnav, newtab, open33, alert, busy, busyanim
abx launches a throwaway Chrome on 9561 (ABX_PROFILE in a temp dir, ABX_PACE=0). A local server on 127.0.0.1:8913
serves the pages below; every GET is logged. One JSON line per command, the full transcript next to the out file.
Busy pages are served on localhost (another site than 127.0.0.1), and run last, so a renderer they stall holds no other
segment's page.
  /start      links to /slow17 (17 s, no-store) which links to /next (sets a cookie: Chrome must fetch /slow17 again)
  /jsnav6     the same, 6 s after it loads (so `open` has ended before it starts)
  /jsnav      sets location to /slow25 (25 s) 1 s after it loads: a navigation the page starts, no act running
  /blank      a link with target=_blank to /slow20 (20 s): the click opens a new tab that is still loading
  /slow33     33 s, past open's 30 s
  /alert      alerts 4 s after it loads (no act running)
  /busy       runs a busy loop for 90 s, 2 s after it loads: a hung page, no dialog
  /busyanim   the same, with a compositor-only CSS animation running (can Chrome still draw it?)
"""
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time

TREE, LABEL, OUT = sys.argv[1:4]
ALL = "issue,jsnav,newtab,open33,alert,busy,busyanim"  # jsnav6: run on its own (r1 verifier second pass)
SEGMENTS = (sys.argv[4] if len(sys.argv) > 4 else ALL).split(",")
PORT, WEB = 9561, 8913
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"v235-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "v235"}
SITE, BUSY_SITE = f"http://127.0.0.1:{WEB}", f"http://localhost:{WEB}"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")
HITS = []
BUSY = "<script>setTimeout(() => { const end = Date.now() + 90000; while (Date.now() < end) {} }, 2000)</script>"
ANIM = ("<style>@keyframes spin{to{transform:rotate(360deg)}} #s{width:80px;height:80px;background:#c33;"
        "will-change:transform;animation:spin 1s linear infinite}</style><div id=s></div>")


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        HITS.append((round(time.time(), 3), self.path))
        secs = {"/slow17": 17, "/slow20": 20, "/slow25": 25, "/slow33": 33}.get(self.path, 0)
        time.sleep(secs)
        extra = {"/start": '<a href="/slow17">Slow page</a>', "/slow17": '<a href="/next">Next page</a>',
                 "/blank": '<a href="/slow20" target="_blank">New tab page</a>',
                 "/jsnav": "<script>setTimeout(() => { location.href = '/slow25' }, 1000)</script>",
                 "/jsnav6": "<script>setTimeout(() => { location.href = '/slow25' }, 6000)</script>",
                 "/alert": "<script>setTimeout(() => alert('from the page'), 4000)</script>",
                 "/busy": BUSY, "/busyanim": ANIM + BUSY}.get(self.path, "")
        body = f"<!doctype html><title>{self.path}</title><p>took {secs} s</p>{extra}"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        if self.path == "/next":
            self.send_header("Set-Cookie", f"seen={time.time()}")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


def abx(step, *a, agent):
    t0 = time.time()
    try:
        p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=dict(ENV, ABX_AGENT=agent),
                           capture_output=True, text=True, timeout=200)
    except subprocess.TimeoutExpired:
        p = subprocess.CompletedProcess(a, -9, "", "TIMEOUT after 200 s")
    secs = round(time.time() - t0, 2)
    with TRANSCRIPT.open("a") as f:
        f.write(f"[{LABEL}] {step} (agent {agent})\n$ abx {' '.join(a)}\n[exit {p.returncode}] [{secs:.2f}s]\n"
                f"--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n")
    row = {"tree": LABEL, "step": step, "agent": agent, "argv": list(a), "exit": p.returncode, "secs": secs,
           "line1": p.stdout.split("\n", 1)[0],
           "url_line": next((l for l in p.stdout.splitlines() if l.startswith("url=")), None),
           "settle_timeout": "settle: timeout" in p.stdout}
    print(json.dumps(row), flush=True)
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")
    return p


def ref(snap, name):
    line = next((l for l in snap.splitlines() if l.strip().startswith(f'- link "{name}" [e')), "[e0]")
    return line.split("[")[-1].split("]")[0]


srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Site)
threading.Thread(target=srv.serve_forever, daemon=True).start()
try:
    if "issue" in SEGMENTS:
        g = "issue"
        abx("Done-when: open S's start page", "open", SITE + "/start", agent=g)
        s = abx("Done-when: snapshot", "snapshot", agent=g)
        abx("Done-when: click the link to S (answers after 17 s)", "click", ref(s.stdout, "Slow page"), agent=g)
        s = abx("Done-when: snapshot", "snapshot", agent=g)
        abx("Done-when: click T (sets a cookie)", "click", ref(s.stdout, "Next page"), agent=g)
        abx("Done-when: back to S (fetched again)", "back", agent=g)
    if "jsnav" in SEGMENTS:
        g = "jsnav"
        abx("jsnav: open a page that navigates itself to a 25 s page after 1 s", "open", SITE + "/jsnav", agent=g)
        time.sleep(2)
        abx("jsnav: snapshot while the page's own navigation is pending", "snapshot", agent=g)
        abx("jsnav: wait for the slow page's text", "wait", "--text", "took 25 s", "--timeout", "60", agent=g)
    if "jsnav6" in SEGMENTS:
        g = "jsnav6"
        abx("jsnav6: open a page that navigates itself to a 25 s page after 6 s", "open", SITE + "/jsnav6", agent=g)
        time.sleep(7)
        abx("jsnav6: snapshot while the page's own navigation is pending", "snapshot", agent=g)
        if "jsnav6ref" in SEGMENTS:  # a ref from that snapshot: is it usable?
            abx("jsnav6ref: click a ref from the snapshot that rode out the hold", "click", "e10", agent=g)
        abx("jsnav6: text while it is still pending", "text", agent=g)
        abx("jsnav6: wait for the slow page's text", "wait", "--text", "took 25 s", "--timeout", "60", agent=g)
    if "newtab" in SEGMENTS:
        g = "newtab"
        abx("newtab: open a page with a target=_blank link to a 20 s page", "open", SITE + "/blank", agent=g)
        s = abx("newtab: snapshot", "snapshot", agent=g)
        abx("newtab: click the link (new tab, still loading)", "click", ref(s.stdout, "New tab page"), agent=g)
        abx("newtab: snapshot after", "snapshot", agent=g)
    if "open33" in SEGMENTS:
        g = "open33"
        abx("open33: open a page that answers after 33 s", "open", SITE + "/slow33", agent=g)
        abx("open33: wait for its text", "wait", "--text", "took 33 s", "--timeout", "60", agent=g)
    if "alert" in SEGMENTS:
        g = "alert"
        abx("alert: open a page that alerts 4 s after load", "open", SITE + "/alert", agent=g)
        abx("alert: wait while the alert is up (no act running)", "wait", "--text", "never there", "--timeout", "8",
            agent=g)
        abx("alert: snapshot while the alert is up", "snapshot", agent=g)
    for g in ("busy", "busyanim"):
        if g in SEGMENTS:
            abx(f"{g}: open a page that runs a 90 s busy loop 2 s after load", "open", f"{BUSY_SITE}/{g}", agent=g)
            time.sleep(3)
            abx(f"{g}: wait while the busy loop runs (a hung page)", "wait", "--text", "never there", "--timeout", "5",
                agent=g)
            abx(f"{g}: snapshot while the busy loop runs", "snapshot", agent=g)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    with open(OUT, "a") as f:
        f.write(json.dumps({"tree": LABEL, "server_gets": HITS}) + "\n")
    print(f"run dir: {RUN}; server GETs: {HITS}")
