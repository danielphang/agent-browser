"""cdp.py against a local fake CDP websocket server; chrome.py helpers.
DESIGN-abx.md v2.1 "Layout: cdp.py", "Chrome lifecycle"; Tests -> Unit (createTarget fake send, > 1 MiB message)."""
import asyncio
import json
import time

import pytest
from websockets.asyncio.server import serve

from abx import cdp, chrome

BIG = 3 * 1024 * 1024  # > 1 MiB (websockets' default max_size)


class FakeChrome:
    """Answers every request; records what it received. Behaviour keyed by method name."""

    def __init__(self):
        self.received = []

    async def handler(self, ws):
        async for raw in ws:
            msg = json.loads(raw)
            self.received.append(msg)
            m, i = msg["method"], msg["id"]
            if m == "Accessibility.getFullAXTree":
                await ws.send(json.dumps({"id": i, "result": {"nodes": [{"nodeId": "1", "name": {"value": "x" * BIG}}]}}))
            elif m == "Page.navigate":
                # event first, then a response to a different id, then ours
                await ws.send(json.dumps({"method": "Page.frameStartedLoading", "params": {"frameId": "F"}}))
                await ws.send(json.dumps({"id": i + 1000, "result": {"wrong": True}}))
                await ws.send(json.dumps({"id": i, "result": {"frameId": "F", "loaderId": "L"},
                                          **({"sessionId": msg["sessionId"]} if "sessionId" in msg else {})}))
            elif m == "DOM.getContentQuads":
                await ws.send(json.dumps({"id": i, "error": {"code": -32000, "message": "No node with given id found"}}))
            elif m == "Runtime.callFunctionOn":
                pass  # never answers -> timeout
            elif m == "Input.dispatchMouseEvent":
                # #8: the event a click causes arrives before the click's own response
                await ws.send(json.dumps({"method": "Page.fileChooserOpened", "sessionId": msg.get("sessionId"),
                                          "params": {"frameId": "F", "mode": "selectSingle", "backendNodeId": 72}}))
                await ws.send(json.dumps({"id": i, "result": {}}))
            elif m == "Page.setInterceptFileChooserDialog":
                await ws.send(json.dumps({"id": i, "result": {}}))
                await asyncio.sleep(0.2)  # #8: an event that arrives after every response was read
                await ws.send(json.dumps({"method": "Page.fileChooserOpened", "sessionId": msg.get("sessionId"),
                                          "params": {"frameId": "F", "mode": "selectMultiple", "backendNodeId": 9}}))
            elif m == "Page.reload":
                # #8 R1-1: a dialog opens before the awaited event; its handler outlasts event()'s timeout
                await ws.send(json.dumps({"id": i, "result": {}}))
                await ws.send(json.dumps({"method": "Page.javascriptDialogOpening", "sessionId": msg.get("sessionId"),
                                          "params": {"type": "alert", "message": "hi"}}))
                await ws.send(json.dumps({"method": "Page.fileChooserOpened", "sessionId": msg.get("sessionId"),
                                          "params": {"frameId": "F", "mode": "selectSingle", "backendNodeId": 5}}))
            elif m == "Target.attachToTarget":
                await ws.send(json.dumps({"id": i, "result": {"sessionId": "SESSION-1"}}))
            else:
                await ws.send(json.dumps({"id": i, "result": {"echo": m}}))


def run(coro_fn):
    async def main():
        fake = FakeChrome()
        async with serve(fake.handler, "127.0.0.1", 0, max_size=None) as server:
            port = server.sockets[0].getsockname()[1]
            c = await cdp.CDP.connect(f"ws://127.0.0.1:{port}/devtools/browser/fake", timeout=5)
            try:
                return await coro_fn(c, fake)
            finally:
                await c.close()

    return asyncio.run(main())


def test_message_larger_than_1_mib():
    async def body(c, fake):
        r = await c.send("Accessibility.getFullAXTree", {}, session_id="S")
        return len(r["nodes"][0]["name"]["value"])

    assert run(body) == BIG


def test_skips_events_and_other_ids():
    async def body(c, fake):
        return await c.send("Page.navigate", {"url": "about:blank"})

    assert run(body) == {"frameId": "F", "loaderId": "L"}


def test_ids_unique_and_session_id_passed():
    async def body(c, fake):
        await c.send("Target.getTargets")
        await c.send("Page.getLayoutMetrics", {}, session_id="S9")
        await c.send("Page.getNavigationHistory", None, session_id="S9")
        return fake.received

    rec = run(body)
    ids = [m["id"] for m in rec]
    assert len(set(ids)) == 3 and ids == sorted(ids)
    assert "sessionId" not in rec[0]
    assert rec[1]["sessionId"] == "S9" and rec[2]["sessionId"] == "S9"
    assert rec[0]["method"] == "Target.getTargets"
    assert isinstance(rec[2].get("params", {}), dict)


def test_error_response_raises_cdperror():
    async def body(c, fake):
        with pytest.raises(cdp.CDPError) as ei:
            await c.send("DOM.getContentQuads", {"backendNodeId": 5}, session_id="S")
        return str(ei.value)

    assert "No node with given id found" in run(body)


def test_timeout_raises():
    async def body(c, fake):
        t = time.monotonic()
        with pytest.raises(TimeoutError):
            await c.send("Runtime.callFunctionOn", {"functionDeclaration": "x"}, session_id="S", timeout=0.3)
        el = time.monotonic() - t
        # client still usable after a timeout
        r = await c.send("Target.getTargets")
        return el, r

    el, r = run(body)
    assert el < 2.0
    assert r == {"echo": "Target.getTargets"}


def test_attach_flatten():
    async def body(c, fake):
        sid = await c.attach("TARGET-1")
        return sid, fake.received[-1]

    sid, msg = run(body)
    assert sid == "SESSION-1"
    assert msg["method"] == "Target.attachToTarget"
    assert msg["params"] == {"targetId": "TARGET-1", "flatten": True}


# ---- events (#8: Page.fileChooserOpened) -----------------------------------
def test_event_seen_while_waiting_for_a_response_is_kept():
    async def body(c, fake):
        await c.send("Input.dispatchMouseEvent", {"type": "mousePressed"}, session_id="S")
        return await c.event("Page.fileChooserOpened", session_id="S", timeout=1)

    assert run(body) == {"frameId": "F", "mode": "selectSingle", "backendNodeId": 72}


def test_event_arriving_later_is_awaited():
    async def body(c, fake):
        await c.send("Page.setInterceptFileChooserDialog", {"enabled": True}, session_id="S")
        t = time.monotonic()
        return await c.event("Page.fileChooserOpened", session_id="S", timeout=2), time.monotonic() - t

    params, waited = run(body)
    assert params["backendNodeId"] == 9 and waited < 1.5


def test_event_of_another_session_or_none_times_out_to_none():
    async def body(c, fake):
        await c.send("Input.dispatchMouseEvent", {"type": "mousePressed"}, session_id="OTHER")
        t = time.monotonic()
        r = await c.event("Page.fileChooserOpened", session_id="S", timeout=0.4)
        return r, time.monotonic() - t, await c.send("Target.getTargets")

    r, waited, after = run(body)
    assert r is None and 0.3 < waited < 1.5
    assert after == {"echo": "Target.getTargets"}  # client still usable


def test_event_lets_a_slow_handler_finish():
    """#8 R1-1: as send(), only waiting for Chrome counts toward event()'s timeout, so a dialog handler's human pause
    is never cancelled mid-way (which would leave the dialog unanswered)."""
    log = []

    async def answer(params, session_id):
        await asyncio.sleep(0.6)
        log.append("answered")

    async def body(c, fake):
        c.handlers["Page.javascriptDialogOpening"] = answer
        await c.send("Page.reload", session_id="S")
        return await c.event("Page.fileChooserOpened", session_id="S", timeout=0.4)

    assert run(body) == {"frameId": "F", "mode": "selectSingle", "backendNodeId": 5}
    assert log == ["answered"]


# ---- chrome.create_agent_target (no focus steal) ---------------------------
def test_create_agent_target_never_steals_focus():
    calls = []

    async def send(method, params=None):
        calls.append((method, params))
        return {"targetId": "NEW-TARGET"}

    tid = asyncio.run(chrome.create_agent_target(send))
    assert tid == "NEW-TARGET"
    assert len(calls) == 1
    method, params = calls[0]
    assert method == "Target.createTarget"
    assert params["newWindow"] is True
    assert params["focus"] is False
    assert params["url"] == "about:blank"


# ---- chrome.pick_new_tab ----------------------------------------------------
def T(tid, typ="page", opener=None, url="about:blank"):
    d = {"targetId": tid, "type": typ, "url": url, "title": "", "attached": False}
    if opener:
        d["openerId"] = opener
    return d


def test_pick_new_tab_by_opener():
    before = [T("A"), T("U1")]
    after = before + [T("X", opener="OTHER"), T("N", opener="A"), T("W", typ="service_worker")]
    assert chrome.pick_new_tab(before, after, "A") == "N"



def test_pick_none_when_ambiguous_or_foreign():
    before = [T("A")]
    assert chrome.pick_new_tab(before, before, "A") is None
    assert chrome.pick_new_tab(before, before + [T("N1")], "A") is None
    assert chrome.pick_new_tab(before, before + [T("N1"), T("N2")], "A") is None
    assert chrome.pick_new_tab(before, before + [T("X", opener="OTHER-AGENT")], "A") is None
    assert chrome.pick_new_tab(before, before + [T("I", typ="iframe")], "A") is None
