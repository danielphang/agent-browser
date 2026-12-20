"""#334 main-vs-branch repro: `abx back` in a tab still loading or crashed, through the real CLI, once per abx tree.

Usage: python3 repro.py <abx project dir> <label> <out.jsonl>
abx launches a throwaway Chrome on 9344 (ABX_PROFILE in a temp dir, ABX_PACE=0). A local server on 127.0.0.1:8793
serves /never (answers after 600 s: not within the run), /once (at once the first time, after 600 s later on),
/c (sets a cookie, so Chrome drops the no-store pages from its back/forward cache) and any other path at once, each
with a link to /never. Each flow runs in its own agent (its own window):
  open   open /a, open /b, open /never (exit 1, still loading), back
  click  open /a, open /b, snapshot, click the link to /never, back
  pback  open /a, open /once, open /c, back (to /once: a pending back that never commits), back
  crash  open /a, open /b, the harness crashes the tab's renderer (Page.crash, test-only), back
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
PORT, WEB = 9344, 8793
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"r334-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0"}
SITE = f"http://127.0.0.1:{WEB}"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")
HITS = []


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        HITS.append((round(time.time(), 3), self.path))
        if self.path == "/never" or (self.path == "/once" and [p for _, p in HITS].count("/once") > 1):
            time.sleep(600)
        body = f'<!doctype html><title>{self.path}</title><p>{self.path}</p><a href="/never">Never page</a>'
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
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


def abx(flow, *a):
    t0 = time.time()
    try:
        p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=dict(ENV, ABX_AGENT=flow),
                           capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        p = subprocess.CompletedProcess(a, -9, "", "TIMEOUT after 180 s")
    secs = round(time.time() - t0, 2)
    with TRANSCRIPT.open("a") as f:
        f.write(f"[{LABEL}] {flow}\n$ abx {' '.join(a)}\n[exit {p.returncode}] [{secs:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    row = {"tree": LABEL, "flow": flow, "argv": list(a), "exit": p.returncode, "secs": secs,
           "line1": p.stdout.split("\n", 1)[0],
           "url_line": next((l for l in p.stdout.splitlines() if l.startswith("url=")), None)}
    print(json.dumps(row), flush=True)
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")
    return p


def crash(flow):
    """Page.crash on the flow's agent tab, through the browser websocket (harness only)."""
    tid = json.loads((RUN / "home" / "agents" / f"{flow}.json").read_text())["targetId"]
    ws_url = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=5).read())
    with connect(ws_url["webSocketDebuggerUrl"], max_size=None) as ws:
        ws.send(json.dumps({"id": 1, "method": "Target.attachToTarget", "params": {"targetId": tid, "flatten": True}}))
        while "id" not in (m := json.loads(ws.recv())) or m["id"] != 1:
            pass
        ws.send(json.dumps({"id": 2, "method": "Page.crash", "sessionId": m["result"]["sessionId"]}))
        time.sleep(2)
    with open(OUT, "a") as f:
        f.write(json.dumps({"tree": LABEL, "flow": flow, "harness": f"Page.crash sent to {tid}"}) + "\n")


srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Site)
threading.Thread(target=srv.serve_forever, daemon=True).start()
try:
    for path in ("/a", "/b", "/never"):
        abx("open", "open", SITE + path)
    abx("open", "back")

    for path in ("/a", "/b"):
        abx("click", "open", SITE + path)
    s = abx("click", "snapshot")
    link = next((l for l in s.stdout.splitlines() if '- link "Never page" [' in l), "[e0]")
    abx("click", "click", link.split("[")[-1].split("]")[0])
    abx("click", "back")

    for path in ("/a", "/once", "/c"):
        abx("pback", "open", SITE + path)
    abx("pback", "back")
    abx("pback", "back")

    for path in ("/a", "/b"):
        abx("crash", "open", SITE + path)
    crash("crash")
    abx("crash", "back")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    with open(OUT, "a") as f:
        f.write(json.dumps({"tree": LABEL, "server_gets": HITS}) + "\n")
    print(f"run dir: {RUN}; server GETs: {HITS}")
