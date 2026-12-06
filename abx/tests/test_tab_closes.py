"""#146: a tab whose page closes it during an act, as a seat, date or sign-in picker does with window.close() in its
click or key handler. abx must continue in the tab that opened it at once, not wait out settle and its reads on the dead
tab and open a new window on the next command. Drives cli.main against a fake Chrome on a local websocket that answers
as real Chrome did (evidence/issues/146-closed-tab-opener/r1-coder/repro-main.txt, spike): once the tab closes,
`Target.detachedFromTarget` for its session, then error -32001 for every call on that session. No Chrome needed."""
import functools
import json
import threading
import time

import pytest
from websockets.sync.server import serve

from abx import chrome, cli

GONE = {"code": -32001, "message": "Session with given id not found."}


class FakeChrome:
    """Pages {id: (url, title, opener)}; a page in `closes_on_enter` closes itself when Enter is released in it."""

    def __init__(self):
        self.pages = {"A": ("http://site.test/seat", "Seat", None), "B": ("http://site.test/picker", "Pick", "A")}
        self.closes_on_enter, self.sessions, self.methods = {"B"}, {}, []

    def handler(self, ws):
        for raw in ws:
            msg = json.loads(raw)
            self.methods.append(msg["method"])
            reply = {"id": msg["id"]}
            if "sessionId" not in msg:
                reply["result"] = self.browser(msg["method"], msg["params"])
            elif (tid := self.sessions[msg["sessionId"]]) not in self.pages:
                reply["error"] = GONE
            else:
                reply.update(result=self.page(tid, msg["method"], msg["params"]), sessionId=msg["sessionId"])
            ws.send(json.dumps(reply))
            if tid_closed := self.closing(msg):
                del self.pages[tid_closed]
                ws.send(json.dumps({"method": "Target.detachedFromTarget",
                                    "params": {"sessionId": msg["sessionId"], "targetId": tid_closed}}))

    def browser(self, method, params):
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": t, "type": "page", "url": u, "title": n, "attached": False,
                                     **({"openerId": o} if o else {})} for t, (u, n, o) in self.pages.items()]}
        if method == "Target.attachToTarget":
            self.sessions["S-" + params["targetId"]] = params["targetId"]
            return {"sessionId": "S-" + params["targetId"]}
        if method == "Target.createTarget":
            self.pages["NEW"] = ("about:blank", "", None)
            return {"targetId": "NEW"}
        return {}

    def page(self, tid, method, params):
        url, title, _ = self.pages[tid]
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        if method != "Runtime.evaluate":
            return {}
        expr = params["expression"]
        if expr == cli.DOC_JS:
            value = [float(ord(tid[0])), 200]
        elif "readyState" in expr:
            value = [url, 10, "complete", 7]
        elif expr.startswith("[location.href, document.title]"):
            value = [url, title]
        elif expr.startswith("[document.title"):
            value = [title, []]
        elif "innerText" in expr:
            value = f"text of {title}"
        else:
            value = ""
        return {"result": {"type": type(value).__name__, "value": value}}

    def closing(self, msg):
        tid = self.sessions.get(msg.get("sessionId"))
        if tid in self.closes_on_enter and tid in self.pages and msg["method"] == "Input.dispatchKeyEvent" \
                and msg["params"].get("type") == "keyUp" and msg["params"].get("key") == "Enter":
            return tid
        return None


@pytest.fixture
def browser(monkeypatch, tmp_path):
    fake = FakeChrome()
    with serve(fake.handler, "127.0.0.1", 0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.socket.getsockname()[1]
        monkeypatch.setattr(chrome, "ensure", lambda *a: f"ws://127.0.0.1:{port}/devtools/browser/fake")
        monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
        monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
        monkeypatch.setattr(cli.CDP, "connect", functools.partial(cli.CDP.connect, timeout=3))
        monkeypatch.setattr(cli.sys, "platform", "darwin")
        for name in ("ABX_PROFILE", "ABX_PROFILE_NAME"):
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv("ABX_HOME", str(tmp_path))
        monkeypatch.setenv("ABX_PORT", str(port))
        monkeypatch.setenv("ABX_AGENT", "shopper")
        monkeypatch.setenv("ABX_PACE", "0")
        (tmp_path / "agents").mkdir()
        (tmp_path / "agents" / "shopper.json").write_text(json.dumps({"targetId": "A", "seen": ["A"]}))
        yield fake


def run_abx(argv, capsys):
    t0 = time.monotonic()
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    return e.value.code, capsys.readouterr().out.splitlines(), time.monotonic() - t0


def test_act_whose_tab_closes_itself_continues_in_the_opener_at_once(browser, capsys):
    code, out, _ = run_abx(["text"], capsys)
    assert code == 0 and out[1] == "new tab: http://site.test/picker"  # A opened B: B is the agent's tab now

    code, out, secs = run_abx(["press", "Enter"], capsys)  # B's Enter handler calls window.close()
    assert code == 0 and out[0] == "ok"
    assert "closed tab: http://site.test/picker" in out
    assert out[-1] == "url=http://site.test/seat title=Seat"
    assert secs < 5, f"{secs:.1f} s: waited on the closed tab"

    code, out, _ = run_abx(["text"], capsys)
    assert code == 0 and out == ["ok", "text of Seat"]
    assert "Target.createTarget" not in browser.methods
