"""#281 proof: `abx snapshot` (cli.main) against a fake Chrome on loopback with a proxy configured. One mode per process,
as each abx command is its own process. `open` and the front-app tools are faked, so no Chrome starts.

argv[1] mode: none | 403 (env proxy answering 403) | down (env proxy on a closed port) |
              system (no env proxy; macOS's system-proxy lookups patched to name a 403 proxy, simulating a system web
              proxy with the default exceptions list) | no_proxy (403 env proxy plus no_proxy=127.0.0.1, the workaround)
Adapted from the issue's proxy_cli.py (self-repair loop 4 scratch)."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from websockets.sync.server import serve as ws_serve


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


mode = sys.argv[1]
seen, launched = [], []
for name in [n for n in os.environ if n.lower().endswith("_proxy")]:
    del os.environ[name]


class Proxy(BaseHTTPRequestHandler):
    def do_GET(self):
        seen.append(("GET", self.path))
        self.send_response(403)
        self.end_headers()
        self.wfile.write(b"blocked by proxy")

    def do_CONNECT(self):
        seen.append(("CONNECT", self.path))
        self.send_response(403)
        self.end_headers()

    def log_message(self, *a):
        pass


def handler(ws):
    for raw in ws:
        m = json.loads(raw)
        r = {"targetInfos": [{"targetId": "T", "type": "page", "url": "about:blank"}]} if m["method"] == "Target.getTargets" else \
            {"sessionId": "S"} if m["method"] == "Target.attachToTarget" else \
            {"targetId": "T"} if m["method"] == "Target.createTarget" else \
            {"nodes": []} if m["method"] == "Accessibility.getFullAXTree" else \
            {"executionContextId": 1} if m["method"] == "Page.createIsolatedWorld" else \
            {"result": {"value": ["http://127.0.0.1/x", "t"] if "location.href" in m["params"].get("expression", "") else ["", []]}}
        ws.send(json.dumps({"id": m["id"], "result": r}))


wss = ws_serve(handler, "127.0.0.1", 0)
threading.Thread(target=wss.serve_forever, daemon=True).start()
ws = f"ws://127.0.0.1:{wss.socket.getsockname()[1]}/devtools/browser/fake"
body = json.dumps({"Browser": "Chrome/158", "webSocketDebuggerUrl": ws}).encode()


class Chrome(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


cport = free_port()
csrv = ThreadingHTTPServer(("127.0.0.1", cport), Chrome)
threading.Thread(target=csrv.serve_forever, daemon=True).start()
pport = free_port()
proxy = f"http://127.0.0.1:{pport}"
if mode != "down":
    psrv = ThreadingHTTPServer(("127.0.0.1", pport), Proxy)
    threading.Thread(target=psrv.serve_forever, daemon=True).start()
if mode in ("403", "down", "no_proxy"):
    os.environ["http_proxy"] = os.environ["https_proxy"] = proxy
if mode == "no_proxy":
    os.environ["no_proxy"] = "127.0.0.1"
if mode == "system":
    urllib.request.getproxies_macosx_sysconf = lambda: {"http": proxy, "https": proxy}
    urllib.request.proxy_bypass_macosx_sysconf = lambda host: False

REAL = subprocess.run


def run(argv, **kw):
    if argv[0] == "open":
        launched.append(argv)
    if argv[0] in ("open", "lsappinfo", "osascript"):
        return subprocess.CompletedProcess(argv, 0, "", "")
    return REAL(argv, **kw)


subprocess.run = run
home = tempfile.mkdtemp()
os.environ.update(ABX_HOME=home, ABX_PORT=str(cport), ABX_PROFILE=home + "/profile")
os.environ.pop("ABX_PROFILE_NAME", None)
import abx  # noqa: E402
from abx import cli  # noqa: E402

print(f"-- mode={mode} abx code={os.path.dirname(abx.__file__)}")
print(f"   proxies urllib sees={urllib.request.getproxies()} system lookup patched={mode == 'system'}; fake Chrome /json/version on "
      f"127.0.0.1:{cport}, its websocket on {ws}")
t = time.monotonic()
try:
    cli.main(["snapshot"])
except SystemExit as e:
    print(f"exit={e.code} after {time.monotonic() - t:.1f}s")
print("proxy saw:", seen)
print("Chrome launches abx ran:", [" ".join(a) for a in launched])
