"""#281 verifier probe: `abx snapshot` (cli.main) against a fake Chrome that serves /json/version AND its CDP
websocket on one loopback port (as real Chrome does), under one proxy environment per process. `open`, `lsappinfo`
and `osascript` are faked, so no Chrome starts. Prints what abx printed, its exit code, every request the proxy saw,
and every Chrome launch abx attempted.

argv[1]: env variant (see VARIANTS). argv[2]: proxy kind, "refusing" (a live proxy that answers 403 to GET and
CONNECT and logs both) or "closed" (the proxy names a port nothing listens on)."""
import json
import os
import socket
import subprocess
import sys
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from websockets.sync.server import serve as ws_serve

VARIANTS = {
    "lower": ["http_proxy", "https_proxy"],
    "upper": ["HTTP_PROXY", "HTTPS_PROXY"],
    "http_only": ["http_proxy"],
    "https_only": ["https_proxy"],
    "ws_only": ["ws_proxy"],
    "all_socks": ["all_proxy"],
}
variant, kind = sys.argv[1], sys.argv[2]
for name in [n for n in os.environ if n.lower().endswith("_proxy")]:
    del os.environ[name]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


seen, launched = [], []


class Proxy(BaseHTTPRequestHandler):
    def _deny(self):
        seen.append((self.command, self.path))
        self.send_response(403)
        self.end_headers()

    do_GET = do_CONNECT = _deny

    def log_message(self, *a):
        pass


def cdp(ws):
    for raw in ws:
        m = json.loads(raw)
        method = m["method"]
        r = ({"targetInfos": [{"targetId": "T", "type": "page", "url": "about:blank", "attached": False}]}
             if method == "Target.getTargets" else
             {"sessionId": "S"} if method == "Target.attachToTarget" else
             {"targetId": "T"} if method == "Target.createTarget" else
             {"nodes": []} if method == "Accessibility.getFullAXTree" else
             {"executionContextId": 1} if method == "Page.createIsolatedWorld" else
             {"result": {"value": ["http://127.0.0.1/x", "t"] if "location.href" in m.get("params", {}).get("expression", "")
                         else ["", []]}})
        ws.send(json.dumps({"id": m["id"], "result": r}))


def version(connection, request):
    if request.path == "/json/version":
        return connection.respond(HTTPStatus.OK, json.dumps({"Browser": "Chrome/158", "webSocketDebuggerUrl": ws_url}))


server = ws_serve(cdp, "127.0.0.1", 0, process_request=version)
port = server.socket.getsockname()[1]
ws_url = f"ws://127.0.0.1:{port}/devtools/browser/fake"
threading.Thread(target=server.serve_forever, daemon=True).start()

pport = free_port()
if kind == "refusing":
    psrv = ThreadingHTTPServer(("127.0.0.1", pport), Proxy)
    threading.Thread(target=psrv.serve_forever, daemon=True).start()
scheme = "socks5h" if variant == "all_socks" else "http"
for name in VARIANTS[variant]:
    os.environ[name] = f"{scheme}://127.0.0.1:{pport}"

REAL = subprocess.run


def run(argv, **kw):
    if argv[0] == "open":
        launched.append(" ".join(argv))
    if argv[0] in ("open", "lsappinfo", "osascript"):
        return subprocess.CompletedProcess(argv, 0, "", "")
    return REAL(argv, **kw)


subprocess.run = run
import tempfile  # noqa: E402

home = tempfile.mkdtemp()
os.environ.update(ABX_HOME=home, ABX_PORT=str(port), ABX_PROFILE=home + "/profile", ABX_AGENT="v281")
os.environ.pop("ABX_PROFILE_NAME", None)
import urllib.request  # noqa: E402

import abx  # noqa: E402
from abx import cli  # noqa: E402

print(f"-- variant={variant} proxy={kind} env={ {n: os.environ[n] for n in VARIANTS[variant]} } "
      f"abx={os.path.dirname(abx.__file__)}")
print(f"   urllib.getproxies()={urllib.request.getproxies()}; fake Chrome on 127.0.0.1:{port}")
t = time.monotonic()
code = 0
try:
    cli.main(["snapshot"])
except SystemExit as e:
    code = e.code
except BaseException as e:  # an uncaught error is a result too
    code = f"uncaught {type(e).__name__}: {e}"
sys.stdout.flush()
print(f"exit={code} after {time.monotonic() - t:.1f}s")
print("proxy saw:", seen)
print("Chrome launches abx ran:", launched)
