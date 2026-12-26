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
        monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)
        monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
        monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
        monkeypatch.setattr(cli.CDP, "connect", functools.partial(cli.CDP.connect, timeout=3))
        monkeypatch.setattr(cli.sys, "platform", "darwin")
        for name in ("ABX_PROFILE",):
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


class CodeField(FakeChrome):
    """B, the picker, is a one-time-code field that closes its tab once it holds two characters, as the r1 verifier's
    chain.html Code input does, so `type` is cut off mid-text. Every question abx asks about the field answers "": it
    takes text, is shown and not covered, and has the focus."""
    typed = ""

    def page(self, tid, method, params):
        if method == "Accessibility.getFullAXTree":
            return {"nodes": [{"nodeId": "1", "role": {"value": "RootWebArea"}, "name": {"value": "Pick"},
                               "childIds": ["7"], "backendDOMNodeId": 1},
                              {"nodeId": "7", "parentId": "1", "role": {"value": "textbox"}, "name": {"value": "Code"},
                               "backendDOMNodeId": 7}]}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": "code"}}
        if method == "Runtime.callFunctionOn":
            return {"result": {"type": "string", "value": ""}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 800, "clientHeight": 600, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            return {"quads": [[100, 100, 300, 100, 300, 130, 100, 130]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": 7}
        return super().page(tid, method, params)

    def closing(self, msg):
        if self.sessions.get(msg.get("sessionId")) == "B" and "B" in self.pages \
                and msg["method"] == "Input.dispatchKeyEvent":
            self.typed += msg["params"].get("text", "")
            return "B" if len(self.typed) == 2 else None
        return None


def test_type_cut_off_by_its_tab_closing_ends_in_an_error_not_ok(browser, capsys):
    """V146-1: the tab closed while abx was still typing; the page got "he" of "hello". `ok` would tell the agent the
    text was typed. The act ends with an error instead, already in the opener, and the next command runs there."""
    browser.__class__ = CodeField
    run_abx(["text"], capsys)
    code, out, _ = run_abx(["snapshot"], capsys)
    assert code == 0 and '- textbox "Code" [e7]' in out

    code, out, _ = run_abx(["type", "e7", "hello"], capsys)
    assert browser.typed == "he"
    assert code == 1 and out[0].startswith("error: the tab closed before type finished")
    assert "closed tab: http://site.test/picker" in out

    code, out, _ = run_abx(["text"], capsys)
    assert code == 0 and out == ["ok", "text of Seat"]
    assert "Target.createTarget" not in browser.methods


class ClosesWhileWaiting(FakeChrome):
    """B never shows the awaited text and closes itself right after `wait` first looks for it, as a picker's timer
    does."""

    def page(self, tid, method, params):
        if ".includes(" in params.get("expression", ""):
            return {"result": {"type": "boolean", "value": False}}
        return super().page(tid, method, params)

    def closing(self, msg):
        if self.sessions.get(msg.get("sessionId")) == "B" and "B" in self.pages \
                and ".includes(" in msg["params"].get("expression", ""):
            return "B"
        return None


def test_read_command_whose_tab_closes_says_so_and_the_next_command_continues_in_the_opener(browser, capsys):
    """V146-2: `wait` (likewise `snapshot`, `text`) whose tab closes while it runs. The error says what happened in
    words SKILL.md lists, not abx's internal exception, and the next command continues in the opener."""
    browser.__class__ = ClosesWhileWaiting
    run_abx(["text"], capsys)

    code, out, secs = run_abx(["wait", "--text", "never appears", "--timeout", "10"], capsys)
    assert code == 1 and out[0].startswith("error: this tab closed")
    assert not any("TabClosed" in line or "Session with given id" in line for line in out)
    assert secs < 5

    code, out, _ = run_abx(["text"], capsys)
    assert out == ["ok", "closed tab: http://site.test/picker", "text of Seat"]


class OpenerServed404(FakeChrome):
    """A, the opener, is a page the site sent with HTTP 404 a minute before the act, as a "no seats left" page can be.
    Each tab answers how long ago its page began loading (60 s) and how many bytes the site sent for it."""

    def page(self, tid, method, params):
        expr = params.get("expression")
        if tid == "A" and expr == cli.DOC_JS:
            return {"result": {"type": "list", "value": [65.0, 404]}}
        if expr == cli.AGE_JS:
            return {"result": {"type": "number", "value": 60000.0}}
        if expr == cli.TRANSFER_JS:
            return {"result": {"type": "number", "value": 2048}}
        return super().page(tid, method, params)


def test_act_whose_tab_closes_reports_no_http_status_of_the_opener(browser, capsys, tmp_path):
    """R2-1: the press only closed the picker, so it loaded no page. The opener's 404 came before it and is no answer
    to it: no `HTTP` line, and the action log records no status for the press."""
    browser.__class__ = OpenerServed404
    run_abx(["text"], capsys)

    code, out, _ = run_abx(["press", "Enter"], capsys)
    assert code == 0 and out[0] == "ok" and "closed tab: http://site.test/picker" in out
    assert not any("HTTP" in line for line in out)
    rows = [json.loads(line) for p in (tmp_path / "runs").rglob("actions.jsonl") for line in p.read_text().splitlines()]
    assert [row["status"] for row in rows if row["command"] == "press"] == [None]
