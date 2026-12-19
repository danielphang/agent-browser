"""One real `abx` command in its own process, against a fake Chrome (a local CDP websocket that answers every method
with {} except getTargets/attachToTarget), so no Chrome starts and no site is contacted. Prints each CDP method the
fake Chrome received on stderr as `cdp: <method>`.

Usage: python abx_child.py <dir holding the abx package> <abx args...>   (ABX_HOME etc. from the environment)"""
import json
import os
import sys
import threading

sys.path.insert(0, sys.argv[1])
from websockets.sync.server import serve  # noqa: E402

from abx import chrome, cli  # noqa: E402

BROWSER = {"Target.getTargets": {"targetInfos": [{"targetId": "T", "type": "page", "url": "http://127.0.0.1/"}]},
           "Target.attachToTarget": {"sessionId": "S"}}


def handler(ws):
    for raw in ws:
        msg = json.loads(raw)
        print(f"cdp: {msg['method']}", file=sys.stderr, flush=True)
        ws.send(json.dumps({"id": msg["id"], "result": BROWSER.get(msg["method"], {})}))


with serve(handler, "127.0.0.1", 0) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.socket.getsockname()[1]
    os.environ["ABX_PORT"] = str(port)
    chrome.ensure = lambda *a: f"ws://127.0.0.1:{port}/devtools/browser/fake"
    print(f"abx from: {cli.__file__}", file=sys.stderr, flush=True)
    cli.main(sys.argv[2:])
