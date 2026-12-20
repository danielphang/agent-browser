"""#334 r1 verifier: `abx back` in a tab still loading or crashed, through the real CLI, once per abx tree.

Usage: python3 repro.py <abx project dir> <label> <out.jsonl>
abx launches a throwaway Chrome on 9346 (ABX_PROFILE in a temp dir). A local server on 127.0.0.1:8795 serves
/never (answers after 600 s: not within the run), /once (at once the first time, after 600 s later on), /c (sets a
cookie), /opener (a target=_blank link to /never), and any other path at once with a link to /never. Pages under /bf/
omit Cache-Control: no-store, so Chrome may keep them in its back/forward cache.
Each flow runs in its own agent (its own window). The coder's four flows, rerun:
  open     open /a, /b, /never (exit 1, still loading), back
  click    open /a, /b, snapshot, click the link to /never, back
  pback    open /a, /once, /c, back (to /once: a pending back that never commits), back
  crash    open /a, /b, the harness crashes the tab's renderer (Page.crash, test-only), back
Paths the tests do not cover:
  samedoc  open /a, /h, /h#x (a same-document entry), /never (still loading), back (to /h, the same document as /h#x)
  newtab   open /opener, snapshot, click its target=_blank link to /never (new tab: still loading), back
  first    open /never as the agent's first page (exit 1), back (no previous page: the agent's own window)
  streak   paced (p.localhost): open /bf/a, /bf/b, harness sets the backoff streak of p.localhost to 2, open /never
           (still loading), back; then the harness reads the streak
  ctl      paced (q.localhost), the control: open /bf/a, /bf/b, streak set to 2, back from the loaded /bf/b; streak read
After each back the harness reads the tab's url from /json/list and evaluates [location.href, document.hidden,
outerWidth, outerHeight] on the tab (Runtime.evaluate through the browser websocket, test-only).
One JSON line per command, the full transcript next to the out file. Kills Chrome and the server."""
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

from websockets.sync.client import connect

TREE, LABEL, OUT = sys.argv[1:4]
PORT, WEB = 9346, 8795
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"r334v-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home")}
SITE = f"http://127.0.0.1:{WEB}"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")
HITS = []


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        HITS.append((round(time.time(), 3), self.headers.get("Host"), self.path))
        if self.path == "/never" or (self.path == "/once" and [h[2] for h in HITS].count("/once") > 1):
            time.sleep(600)
        if self.path == "/opener":
            body = '<!doctype html><title>/opener</title><a href="/never" target="_blank">Never tab</a>'
        else:
            body = f'<!doctype html><title>{self.path}</title><p>{self.path}</p><a href="/never">Never page</a>'
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        if not self.path.startswith("/bf/"):
            self.send_header("Cache-Control", "no-store")
        if self.path == "/c":
            self.send_header("Set-Cookie", f"seen={time.time()}")
        self.end_headers()
        try:
            self.wfile.write(body.encode())
        except OSError:
            pass

    def log_message(self, *a):
        pass


def log(row):
    print(json.dumps(row), flush=True)
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")


def abx(flow, *a, paced=False):
    t0 = time.time()
    env = dict(ENV, ABX_AGENT=flow)
    if not paced:
        env["ABX_PACE"] = "0"
    try:
        p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=env, capture_output=True, text=True,
                           timeout=200)
    except subprocess.TimeoutExpired:
        p = subprocess.CompletedProcess(a, -9, "", "TIMEOUT after 200 s")
    secs = round(time.time() - t0, 2)
    with TRANSCRIPT.open("a") as f:
        f.write(f"[{LABEL}] {flow}\n$ abx {' '.join(a)}\n[exit {p.returncode}] [{secs:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    log({"tree": LABEL, "flow": flow, "argv": list(a), "exit": p.returncode, "secs": secs,
         "line1": p.stdout.split("\n", 1)[0], "lines": p.stdout.splitlines()[1:6]})
    return p


def target_id(flow):
    return json.loads((RUN / "home" / "agents" / f"{flow}.json").read_text())["targetId"]


def browser_ws():
    return json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=5).read())[
        "webSocketDebuggerUrl"]


def on_tab(tid, method, params=None, timeout=5):
    """One call on the tab's session through the browser websocket (harness only); (result or error, seconds)."""
    with connect(browser_ws(), max_size=None) as ws:
        ws.send(json.dumps({"id": 1, "method": "Target.attachToTarget", "params": {"targetId": tid, "flatten": True}}))
        while "id" not in (m := json.loads(ws.recv())) or m["id"] != 1:
            pass
        sid = m["result"]["sessionId"]
        t0 = time.time()
        ws.send(json.dumps({"id": 2, "method": method, "params": params or {}, "sessionId": sid}))
        try:
            while "id" not in (m := json.loads(ws.recv(timeout=timeout))) or m["id"] != 2:
                pass
            out = m.get("result", m.get("error"))
        except TimeoutError:
            out = "TIMEOUT"
        ws.send(json.dumps({"id": 3, "method": "Target.detachFromTarget", "params": {"sessionId": sid}}))
        return out, round(time.time() - t0, 3)


def look(flow, note):
    """The tab abx's state names: its url per /json/list, and what its page reads."""
    tid = target_id(flow)
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())
    url = next((t["url"] for t in tabs if t["id"] == tid), "(tab gone)")
    page = on_tab(tid, "Runtime.evaluate", {
        "expression": "[location.href, document.hidden, outerWidth, outerHeight]", "returnByValue": True})
    hist = on_tab(tid, "Page.getNavigationHistory")
    if isinstance(hist[0], dict) and "entries" in hist[0]:
        hist = (hist[0]["currentIndex"], [e["url"].replace(SITE, "") for e in hist[0]["entries"]])
    log({"tree": LABEL, "flow": flow, "harness": note, "json_list_url": url, "page": page, "history": hist,
         "pages_open": [t["url"] for t in tabs if t["type"] == "page"]})


def crash(flow):
    log({"tree": LABEL, "flow": flow, "harness": "Page.crash", "result": on_tab(target_id(flow), "Page.crash", timeout=2)})


def streak(flow, domain, n=None):
    path = RUN / "home" / "pacing.json"
    st = json.loads(path.read_text()) if path.exists() else {}
    if n is not None:
        st.setdefault("backoff", {})[domain] = n
        st.setdefault("next", {})[domain] = 0.0
        path.write_text(json.dumps(st))
    log({"tree": LABEL, "flow": flow, "harness": f"pacing.json backoff[{domain}]" + (f" set to {n}" if n else ""),
         "backoff": st.get("backoff", {}).get(domain)})


def link(flow, name):
    s = abx(flow, "snapshot")
    line = next((l for l in s.stdout.splitlines() if f'- link "{name}" [' in l), "[e0]")
    return line.split("[")[-1].split("]")[0]


srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Site)
threading.Thread(target=srv.serve_forever, daemon=True).start()
try:
    for path in ("/a", "/b", "/never"):
        abx("open", "open", SITE + path)
    abx("open", "back")
    look("open", "after back")

    for path in ("/a", "/b"):
        abx("click", "open", SITE + path)
    abx("click", "click", link("click", "Never page"))
    abx("click", "back")
    look("click", "after back")

    for path in ("/a", "/once", "/c"):
        abx("pback", "open", SITE + path)
    abx("pback", "back")
    abx("pback", "back")
    look("pback", "after second back")

    for path in ("/a", "/b"):
        abx("crash", "open", SITE + path)
    crash("crash")
    time.sleep(1)
    abx("crash", "back")
    look("crash", "after back")

    for path in ("/a", "/h", "/h#x", "/never"):
        abx("samedoc", "open", SITE + path)
    look("samedoc", "before back")
    abx("samedoc", "back")
    look("samedoc", "after back")
    time.sleep(5)
    look("samedoc", "5 s after back")

    abx("newtab", "open", SITE + "/opener")
    abx("newtab", "click", link("newtab", "Never tab"))
    look("newtab", "after click")
    abx("newtab", "back")
    look("newtab", "after back")

    abx("first", "open", SITE + "/never")
    abx("first", "back")
    look("first", "after back")

    p = f"http://p.localhost:{WEB}"
    for path in ("/bf/a", "/bf/b"):
        abx("streak", "open", p + path, paced=True)
    streak("streak", "p.localhost", 2)
    abx("streak", "open", p + "/never", paced=True)
    abx("streak", "back", paced=True)
    streak("streak", "p.localhost")
    look("streak", "after back")

    q = f"http://q.localhost:{WEB}"
    for path in ("/bf/a", "/bf/b"):
        abx("ctl", "open", q + path, paced=True)
    streak("ctl", "q.localhost", 2)
    abx("ctl", "back", paced=True)
    streak("ctl", "q.localhost")
    look("ctl", "after back")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    log({"tree": LABEL, "server_gets": HITS})
    print(f"run dir: {RUN}")
