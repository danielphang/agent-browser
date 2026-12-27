"""#307: the integration harness (stealth-check/t_abx.py) reaches its test Chrome directly, as abx does since #281,
when http_proxy and https_proxy name a closed port or a proxy that refuses every request, and no_proxy is unset."""
import ast
import importlib.util
import json
import sys
import threading
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from websockets.sync.server import serve

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"
EVAL = {"result": {"type": "number", "value": 2}}


@pytest.fixture
def t(tmp_path, monkeypatch):
    """A fresh copy of the harness module: no CLI args from pytest, scratch dirs under tmp_path."""
    monkeypatch.setattr(sys, "argv", [str(HARNESS)])
    monkeypatch.setenv("ABX_IT_BASE", str(tmp_path))
    spec = importlib.util.spec_from_file_location("t_abx_under_test", HARNESS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Refuse(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_error(403, "blocked by proxy")

    do_PUT = do_CONNECT = do_GET

    def log_message(self, *args):
        pass


@pytest.fixture(params=["closed", "refusing"])
def proxied_chrome(request, t, monkeypatch):
    """A fake Chrome on the harness's CDP port: /json/list lists one page target, whose websocket answers
    Runtime.evaluate and DOM.getDocument. The proxy variables name a closed port or a proxy that refuses every request.
    urlopen keeps the opener of its first call, with that call's proxies, for the life of the process, so none is
    kept from an earlier test, nor left for a later one. Yields the methods the page websocket received."""
    urllib.request.install_opener(None)
    proxy = ThreadingHTTPServer(("127.0.0.1", 0), Refuse)
    proxy_port = proxy.server_address[1]
    if request.param == "refusing":
        threading.Thread(target=proxy.serve_forever, daemon=True).start()
    else:
        proxy.server_close()
    for name in ("no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    for name in ("http_proxy", "https_proxy"):
        monkeypatch.setenv(name, f"http://127.0.0.1:{proxy_port}")
    received = []

    def json_list(connection, req):
        if req.path == "/json/list":
            return connection.respond(HTTPStatus.OK, json.dumps([{
                "id": "P1", "type": "page", "url": "http://127.0.0.1:8771/probe.html",
                "webSocketDebuggerUrl": f"ws://127.0.0.1:{t.CDP_PORT}/devtools/page/P1"}]))

    def page(ws):
        for raw in ws:
            m = json.loads(raw)
            received.append(m["method"])
            if m["method"] == "Runtime.evaluate":
                ws.send(json.dumps({"id": m["id"], "result": EVAL}))
            elif m["method"] == "DOM.getDocument":
                ws.send(json.dumps({"id": m["id"], "result": {"root": {"nodeName": "#document"}}}))

    with serve(page, "127.0.0.1", 0, process_request=json_list) as server:
        monkeypatch.setattr(t, "CDP_PORT", server.socket.getsockname()[1])
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield received
    urllib.request.install_opener(None)
    if request.param == "refusing":
        proxy.shutdown()
        proxy.server_close()


def test_main_world_eval_reaches_the_test_chrome(t, proxied_chrome):
    assert t.cdp_main_world_eval("probe.html", "1 + 1") == {"id": 1, "result": EVAL}
    assert proxied_chrome == ["Runtime.evaluate"]


def test_shadow_boxes_reaches_the_test_chrome(t, proxied_chrome):
    assert t.shadow_boxes("probe.html", "thumb") == {}
    assert proxied_chrome == ["DOM.getDocument"]


def test_crash_renderer_reaches_the_test_chrome(t, proxied_chrome):
    t.crash_renderer("P1")
    assert proxied_chrome == ["Page.crash"]


def test_no_harness_call_takes_the_default_proxy():
    """urlopen and websockets' connect go through http_proxy and https_proxy unless told otherwise. The cases above
    reach three helpers; this case reads every call in the harness."""
    calls = [(n, getattr(n.func, "attr", getattr(n.func, "id", None)))
             for n in ast.walk(ast.parse(HARNESS.read_text())) if isinstance(n, ast.Call)]
    urlopen = [c.lineno for c, name in calls if name == "urlopen"]
    proxied_connect = [c.lineno for c, name in calls if name == "connect" and not any(
        k.arg == "proxy" and isinstance(k.value, ast.Constant) and k.value.value is None for k in c.keywords)]
    assert (urlopen, proxied_connect) == ([], [])
