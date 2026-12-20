"""#334 rf1 coder, V334-1: does a back or open from a tab still loading keep or end the site's 429/503 backoff streak?

Usage: python3 repro_streak.py <abx project dir> <label> <out.jsonl>
Trimmed from r1-verifier/repro/repro.py (same server, same harness reads), on lane ports: throwaway Chrome on 9341
(ABX_PROFILE in a temp dir), local server on 127.0.0.1:8781. /never answers after 600 s (not within the run); every
other path answers at once. Pages under /bf/ omit Cache-Control: no-store, so Chrome may keep them in its back/forward
cache, or take them from its HTTP cache. The others send no-store; Chrome 159 still restores such a page from its
back/forward cache (first-before.jsonl: no GET for /a after back) unless a cookie changed after it left the page, and
/c sets one, so after /a then /c Chrome asks the site for /a again. Every flow is paced on its own *.localhost host,
in its own agent, and the harness sets that host's backoff streak to 2 in pacing.json before the act under test.
  restore_loading  p: open /bf/a, /bf/b, open /never (still loading), back   (/bf/a from either cache)
  nostore_loading  n: open /a, /b, open /never (still loading), back         (/a from the back/forward cache)
  fetch_loading    r: open /a, /c, open /never (still loading), back         (the site answers /a again)
  open_loading     t: open /a, open /never (still loading), open /b          (the site answers /b)
  restore_loaded   q: open /bf/a, /bf/b, back                                (control: from a loaded tab)
  nostore_loaded   m: open /a, /b, back                                      (control: from a loaded tab)
  fetch_loaded     s: open /a, /c, back                                      (control: refetch from a loaded tab)
After the act the harness reads the page the tab shows (Runtime.evaluate through the browser websocket, test-only):
[location.href, performance.now(), its navigation entry's type and transferSize]. A back/forward cache restore keeps
its first load's entry (type navigate, transferSize > 0) and an age older than the act; an HTTP cache load is a new
document with type back_forward and transferSize 0. Then it logs the streak and the GETs the server saw for that host
since the streak was set."""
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
PORT, WEB = 9341, 8781
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"r334c-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home")}
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")
HITS = []


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        HITS.append((round(time.time(), 3), self.headers.get("Host"), self.path))
        if self.path == "/never":
            time.sleep(600)
        body = f'<!doctype html><title>{self.path}</title><p>{self.path}</p>'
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


def abx(flow, *a):
    t0 = time.time()
    try:
        p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=dict(ENV, ABX_AGENT=flow),
                           capture_output=True, text=True, timeout=200)
    except subprocess.TimeoutExpired:
        p = subprocess.CompletedProcess(a, -9, "", "TIMEOUT after 200 s")
    secs = round(time.time() - t0, 2)
    with TRANSCRIPT.open("a") as f:
        f.write(f"[{LABEL}] {flow}\n$ abx {' '.join(a)}\n[exit {p.returncode}] [{secs:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    log({"tree": LABEL, "flow": flow, "argv": list(a), "exit": p.returncode, "secs": secs,
         "line1": p.stdout.split("\n", 1)[0], "lines": p.stdout.splitlines()[1:6]})


def on_tab(tid, method, params=None, timeout=5):
    """One call on the tab's session through the browser websocket (harness only); its result, error or TIMEOUT."""
    ver = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=5).read())
    with connect(ver["webSocketDebuggerUrl"], max_size=None) as ws:
        ws.send(json.dumps({"id": 1, "method": "Target.attachToTarget", "params": {"targetId": tid, "flatten": True}}))
        while "id" not in (m := json.loads(ws.recv())) or m["id"] != 1:
            pass
        sid = m["result"]["sessionId"]
        ws.send(json.dumps({"id": 2, "method": method, "params": params or {}, "sessionId": sid}))
        try:
            while "id" not in (m := json.loads(ws.recv(timeout=timeout))) or m["id"] != 2:
                pass
            out = m.get("result", m.get("error"))
        except TimeoutError:
            out = "TIMEOUT"
        ws.send(json.dumps({"id": 3, "method": "Target.detachFromTarget", "params": {"sessionId": sid}}))
        return out


def look(flow):
    tid = json.loads((RUN / "home" / "agents" / f"{flow}.json").read_text())["targetId"]
    page = on_tab(tid, "Runtime.evaluate", {"returnByValue": True, "expression": (
        "(e => [location.href, Math.round(performance.now()), e.type, e.transferSize])"
        "(performance.getEntriesByType('navigation')[0] || {})")})
    log({"tree": LABEL, "flow": flow, "harness": "page after the act: [href, age ms, entry type, transferSize]",
         "page": page.get("result", {}).get("value", page) if isinstance(page, dict) else page})


def set_streak(flow, host):
    path = RUN / "home" / "pacing.json"
    st = json.loads(path.read_text())
    st.setdefault("backoff", {})[host] = 2
    st.setdefault("next", {})[host] = 0.0
    path.write_text(json.dumps(st))
    log({"tree": LABEL, "flow": flow, "harness": f"pacing.json backoff[{host}] set to 2", "backoff": 2})
    return time.time()


def read_streak(flow, host, since):
    st = json.loads((RUN / "home" / "pacing.json").read_text())
    log({"tree": LABEL, "flow": flow, "harness": f"pacing.json backoff[{host}] after the act",
         "backoff": st.get("backoff", {}).get(host),
         "gets_since_set": [p for t, h, p in HITS if t >= since and h.startswith(f"{host}:")]})


def flow(name, host, setup, act):
    site = f"http://{host}:{WEB}"
    for path in setup:
        abx(name, "open", site + path)
    since = set_streak(name, host)
    for a in act:
        abx(name, *[site + x if x.startswith("/") else x for x in a])
    look(name)
    read_streak(name, host, since)


srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Site)
threading.Thread(target=srv.serve_forever, daemon=True).start()
try:
    flow("restore_loading", "p.localhost", ["/bf/a", "/bf/b"], [["open", "/never"], ["back"]])
    flow("nostore_loading", "n.localhost", ["/a", "/b"], [["open", "/never"], ["back"]])
    flow("fetch_loading", "r.localhost", ["/a", "/c"], [["open", "/never"], ["back"]])
    flow("open_loading", "t.localhost", ["/a"], [["open", "/never"], ["open", "/b"]])
    flow("restore_loaded", "q.localhost", ["/bf/a", "/bf/b"], [["back"]])
    flow("nostore_loaded", "m.localhost", ["/a", "/b"], [["back"]])
    flow("fetch_loaded", "s.localhost", ["/a", "/c"], [["back"]])
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    log({"tree": LABEL, "server_gets": HITS})
    print(f"run dir: {RUN}")
