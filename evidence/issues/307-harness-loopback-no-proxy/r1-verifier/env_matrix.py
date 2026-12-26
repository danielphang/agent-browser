"""#307 r1 verifier: the harness's loopback helpers under proxy environment variants the unit tests do not set.
Usage: uv run --project abx python env_matrix.py <path to t_abx.py>. A fake Chrome on loopback serves /json/list, a
page websocket and /json/close; each variant sets only its own variables. Prints one line per helper per variant."""
import importlib.util
import json
import os
import sys
import tempfile
import threading
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from websockets.sync.server import serve

HARNESS = sys.argv[1]
PROXY_VARS = ("http_proxy", "https_proxy", "all_proxy", "no_proxy",
              "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY")
for k in PROXY_VARS:
    os.environ.pop(k, None)
os.environ["ABX_IT_BASE"] = tempfile.mkdtemp()
sys.argv = [HARNESS]
spec = importlib.util.spec_from_file_location("t_abx_matrix", HARNESS)
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)


class Refuse(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_error(403, "blocked by proxy")

    do_PUT = do_CONNECT = do_GET

    def log_message(self, *a):
        pass


refusing = ThreadingHTTPServer(("127.0.0.1", 0), Refuse)
threading.Thread(target=refusing.serve_forever, daemon=True).start()
REF = f"http://127.0.0.1:{refusing.server_address[1]}"
closed = ThreadingHTTPServer(("127.0.0.1", 0), Refuse)
CLOSED = f"http://127.0.0.1:{closed.server_address[1]}"
closed.server_close()

received = []


def http(connection, req):
    if req.path == "/json/list":
        return connection.respond(HTTPStatus.OK, json.dumps([{
            "id": "P1", "type": "page", "url": "http://127.0.0.1:8871/probe.html",
            "webSocketDebuggerUrl": f"ws://127.0.0.1:{t.CDP_PORT}/devtools/page/P1"}]))
    if req.path.startswith("/json/close/"):
        received.append("close")
        return connection.respond(HTTPStatus.OK, "Target is closing")


def page(ws):
    for raw in ws:
        m = json.loads(raw)
        received.append(m["method"])
        if m["method"] == "Runtime.evaluate":
            ws.send(json.dumps({"id": m["id"], "result": {"result": {"type": "number", "value": 2}}}))


server = serve(page, "127.0.0.1", 0, process_request=http)
t.CDP_PORT = server.socket.getsockname()[1]
threading.Thread(target=server.serve_forever, daemon=True).start()

VARIANTS = {
    "none (control)": {},
    "lowercase http/https -> closed": {"http_proxy": CLOSED, "https_proxy": CLOSED},
    "uppercase HTTP/HTTPS -> refusing": {"HTTP_PROXY": REF, "HTTPS_PROXY": REF},
    "all_proxy only -> refusing": {"all_proxy": REF},
    "ALL_PROXY=socks5h only -> closed": {"ALL_PROXY": CLOSED.replace("http", "socks5h")},
    "http/https -> refusing, no_proxy=127.0.0.1 (control)": {"http_proxy": REF, "https_proxy": REF,
                                                             "no_proxy": "127.0.0.1"},
}
for name, env in VARIANTS.items():
    for k in PROXY_VARS:
        os.environ.pop(k, None)
    os.environ.update(env)
    urllib.request.install_opener(None)  # urlopen's global opener reads the proxies on its first call
    for helper, call in (("cdp_main_world_eval", lambda: t.cdp_main_world_eval("probe.html", "1 + 1")),
                         ("page_target", lambda: t.page_target("P1")),
                         ("crash_renderer", lambda: t.crash_renderer("P1"))):
        received.clear()
        try:
            out = call()
            print(f"{name:55} {helper:20} ok  got={str(out)[:60]!r} fake chrome saw={received}")
        except Exception as e:  # noqa: BLE001 - recording any failure is the point
            print(f"{name:55} {helper:20} ERR {type(e).__name__}: {str(e)[:90]}")
