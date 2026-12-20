"""#334 r1 verifier, second script: `back` from a tab still loading to an entry whose site never answers either.

Usage: python3 repro_slowback.py <abx project dir> <label> <out.jsonl>
Same server, ports and harness as repro.py (CDP 9346, web 8795); run it after repro.py, never beside it.
  slowback  open /a, /once, /c, /never (exit 1, still loading), back (to /once, whose second fetch never answers)
  slowback2 open /a, /b, /never (exit 1), back (lands /a), then open /never again (exit 1) and back twice more"""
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
    for path in ("/a", "/once", "/c", "/never"):
        abx("slowback", "open", SITE + path)
    abx("slowback", "back")
    look("slowback", "after back")
    abx("slowback", "snapshot")

    for path in ("/a", "/b", "/never"):
        abx("slowback2", "open", SITE + path)
    abx("slowback2", "back")
    abx("slowback2", "open", SITE + "/never")
    abx("slowback2", "back")
    look("slowback2", "after second back")
    abx("slowback2", "back")
    look("slowback2", "after third back")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    log({"tree": LABEL, "server_gets": HITS})
    print(f"run dir: {RUN}")
