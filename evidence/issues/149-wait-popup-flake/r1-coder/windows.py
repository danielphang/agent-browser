"""#149: after check_wait_popup, which Chrome window holds the opener and which holds the page's tab
(Browser.getWindowForTarget over the harness's own browser connection; test code, not abx). Run through run_check.py:
    uv run --project <root>/abx python run_check.py <root> <this file>:windows"""
import json


def windows(t):
    t.check_wait_popup()
    from websockets.sync.client import connect
    ver = json.loads(t.DIRECT.open(f"http://127.0.0.1:{t.CDP_PORT}/json/version", timeout=5).read())
    pages = [p for p in json.loads(t.DIRECT.open(f"http://127.0.0.1:{t.CDP_PORT}/json/list", timeout=5).read())
             if p.get("type") == "page" and "waitpopup.html" in p.get("url", "")]
    with connect(ver["webSocketDebuggerUrl"], max_size=None, proxy=None) as c:
        for i, p in enumerate(pages, 1):
            c.send(json.dumps({"id": i, "method": "Browser.getWindowForTarget", "params": {"targetId": p["id"]}}))
            while (m := json.loads(c.recv())).get("id") != i:
                pass
            print("window:", p["url"], json.dumps(m.get("result", m)), flush=True)
