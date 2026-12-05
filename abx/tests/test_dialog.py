"""Issue #11: JS dialogs (alert/confirm/prompt) opened by an abx action are closed by abx and reported.

Spike (evidence/issues/11-close-js-dialogs/r1-coder/spike*.txt, Chrome 158): a dialog can only be closed from a session
that sent `Page.enable` before it opened; the call that caused it (e.g. the mouseReleased of a click) does not answer
until the dialog is closed. So the CDP client must act on `Page.javascriptDialogOpening` while it waits for that call,
and the policy (`--dialog accept|dismiss`, default dismiss) is chosen per command."""
import asyncio
import json
import random
import time

import pytest
from websockets.asyncio.server import serve

from abx import cdp, cli, human

DIALOG = {"url": "http://127.0.0.1/dialog.html", "frameId": "F", "message": "Delete the probe item?",
          "type": "confirm", "hasBrowserHandler": True, "defaultPrompt": ""}


class DialogChrome:
    """Like Chrome while a click opens a dialog: the mouse event's answer waits until the dialog is handled."""

    def __init__(self):
        self.received = []

    async def handler(self, ws):
        async for raw in ws:
            msg = json.loads(raw)
            self.received.append(msg)
            m, i, sid = msg["method"], msg["id"], msg.get("sessionId")
            if m == "Input.dispatchMouseEvent":
                await ws.send(json.dumps({"method": "Page.javascriptDialogOpening", "params": DIALOG, "sessionId": sid}))
                self.pending = (i, sid)
            elif m == "Page.handleJavaScriptDialog":
                await ws.send(json.dumps({"id": i, "result": {}, "sessionId": sid}))
                await ws.send(json.dumps({"method": "Page.javascriptDialogClosed", "sessionId": sid,
                                          "params": {"frameId": "F", "result": msg["params"]["accept"],
                                                     "userInput": msg["params"].get("promptText", "")}}))
                pi, psid = self.pending
                await ws.send(json.dumps({"id": pi, "result": {}, "sessionId": psid}))
            else:
                await ws.send(json.dumps({"id": i, "result": {}, **({"sessionId": sid} if sid else {})}))


def run(coro_fn):
    async def main():
        fake = DialogChrome()
        async with serve(fake.handler, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            c = await cdp.CDP.connect(f"ws://127.0.0.1:{port}/devtools/browser/fake", timeout=3)
            try:
                return await coro_fn(c, fake)
            finally:
                await c.close()

    return asyncio.run(main())


# ---- cdp.py: event handlers run while a call waits; post() sends without waiting ------------------------------------
def test_event_handler_closes_dialog_while_call_waits():
    seen = []

    async def body(c, fake):
        async def on_dialog(params, session_id):
            seen.append((params, session_id))
            await c.post("Page.handleJavaScriptDialog", {"accept": False}, session_id=session_id)

        c.handlers["Page.javascriptDialogOpening"] = on_dialog
        r = await c.send("Input.dispatchMouseEvent", {"type": "mouseReleased"}, session_id="S1")
        after = await c.send("Target.getTargets")  # client still in step after the dialog
        return r, after, fake.received

    r, after, rec = run(body)
    assert r == {} and after == {}
    assert seen == [(DIALOG, "S1")]
    handle = [m for m in rec if m["method"] == "Page.handleJavaScriptDialog"]
    assert len(handle) == 1 and handle[0]["sessionId"] == "S1" and handle[0]["params"] == {"accept": False}
    assert len({m["id"] for m in rec}) == len(rec), "post() must use a fresh id"


def test_without_handler_the_call_hangs():
    """The bug: nothing answers the dialog, so the call that opened it never returns."""
    async def body(c, fake):
        with pytest.raises(TimeoutError):
            await c.send("Input.dispatchMouseEvent", {"type": "mouseReleased"}, session_id="S1", timeout=0.5)

    run(body)


# ---- cli.Run: policy, human pause, report line ----------------------------------------------------------------------
class RecCDP:
    def __init__(self):
        self.posted, self.sent = [], []

    async def post(self, method, params=None, *, session_id=None):
        self.posted.append((method, params, session_id))

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        self.sent.append((method, params, session_id))
        return {}


def handle(monkeypatch, argv, dialog):
    slept = []

    async def fake_sleep(s):
        slept.append(s)

    monkeypatch.setattr(cli.asyncio, "sleep", fake_sleep)
    run_ = cli.Run(cli.parser().parse_args(argv), {})
    run_.cdp = RecCDP()
    asyncio.run(run_.on_dialog(dialog, "S1"))
    return run_, slept


def test_default_dismisses_and_reports_text(monkeypatch):
    r, slept = handle(monkeypatch, ["click", "e5"], DIALOG)
    assert r.cdp.posted == [("Page.handleJavaScriptDialog", {"accept": False}, "S1")]
    assert r.lines[0].startswith('dialog: confirm "Delete the probe item?" -> dismissed')
    assert "--dialog accept" in r.lines[0]  # tells the agent how to answer OK instead
    assert len(slept) == 1 and slept[0] >= 0.5  # never a superhuman instant answer


def test_accept_confirm(monkeypatch):
    r, _ = handle(monkeypatch, ["click", "e5", "--dialog", "accept"], DIALOG)
    assert r.cdp.posted == [("Page.handleJavaScriptDialog", {"accept": True}, "S1")]
    assert r.lines[0] == 'dialog: confirm "Delete the probe item?" -> accepted'


def test_accept_prompt_uses_its_default_text(monkeypatch):
    """Pressing OK on a prompt returns what is in its box (the default); CDP's accept alone would return ''."""
    d = dict(DIALOG, type="prompt", message="Your name?", defaultPrompt="probe default")
    r, _ = handle(monkeypatch, ["press", "Enter", "--dialog", "accept"], d)
    assert r.cdp.posted == [("Page.handleJavaScriptDialog", {"accept": True, "promptText": "probe default"}, "S1")]
    assert r.lines[0] == 'dialog: prompt "Your name?" -> accepted'


def test_alert_has_one_button_so_no_hint(monkeypatch):
    d = dict(DIALOG, type="alert", message="Saved")
    r, _ = handle(monkeypatch, ["click", "e5"], d)
    assert r.cdp.posted == [("Page.handleJavaScriptDialog", {"accept": False}, "S1")]
    assert r.lines[0] == 'dialog: alert "Saved" -> dismissed'


def test_multiline_message_stays_on_one_line(monkeypatch):
    d = dict(DIALOG, message='Line one\nsaid "hi"')
    r, _ = handle(monkeypatch, ["open", "http://x/"], d)
    assert "\n" not in r.lines[0] and r.lines[0].startswith('dialog: confirm "Line one\\nsaid \\"hi\\"" -> dismissed')


def test_observe_commands_dismiss(monkeypatch):
    r, _ = handle(monkeypatch, ["snapshot"], DIALOG)
    assert r.cdp.posted == [("Page.handleJavaScriptDialog", {"accept": False}, "S1")]


def test_act_tab_enables_page_before_acting():
    """Page.enable must be on the acting session before the input that may open a dialog (spike)."""
    r = cli.Run(cli.parser().parse_args(["click", "e5"]), {})
    r.cdp = RecCDP()
    r.tab = cli.Tab(r.cdp, "T1", "S1")
    asyncio.run(r.ready_tab())
    assert [m for m, _, _ in r.cdp.sent] == ["Emulation.setFocusEmulationEnabled", "Page.enable"]
    assert all(sid == "S1" for _, _, sid in r.cdp.sent)


# ---- parser -----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("argv", [["click", "e5"], ["click", "10,20"], ["type", "e3", "hi"], ["press", "Enter"],
                                  ["open", "http://x/"], ["back"], ["scroll", "down"]])
def test_act_commands_take_dialog_flag(argv):
    assert cli.parser().parse_args(argv).dialog == "dismiss"
    assert cli.parser().parse_args(argv + ["--dialog", "accept"]).dialog == "accept"


def test_bad_dialog_value_is_usage_error():
    with pytest.raises(SystemExit) as e:
        cli.parser().parse_args(["click", "e5", "--dialog", "maybe"])
    assert e.value.code == 2


# ---- human.dialog_ms ----------------------------------------------------------------------------------------------------
def test_dialog_pause_human_and_grows_with_text():
    rng = random.Random(7)
    short = [human.dialog_ms(5, rng) for _ in range(200)]
    long = [human.dialog_ms(300, rng) for _ in range(200)]
    assert all(500 <= v <= 5000 for v in short + long)
    assert min(long) > max(short) - 1000 and sum(long) / 200 > sum(short) / 200 + 1000
    assert len({round(v) for v in short}) > 100  # jittered, not a constant


# ---- r2 verifier V3: a dialog opening after the act (during close) is not answered unseen ----------------------------
def test_close_does_not_answer_a_late_dialog(tmp_path):
    class LateDialogCDP(RecCDP):
        def __init__(self):
            super().__init__()
            self.handlers = {}

        async def send(self, method, params=None, *, session_id=None, timeout=None):
            if handler := self.handlers.get("Page.javascriptDialogOpening"):  # the event arrives while close() waits
                await handler(DIALOG, "S1")
            return {"targetInfos": []}

        async def close(self):
            pass

    r = cli.Run(cli.parser().parse_args(["click", "e5", "--dialog", "accept"]), {"ABX_HOME": str(tmp_path)})
    r.state_path.parent.mkdir(parents=True)
    r.cdp = LateDialogCDP()
    r.cdp.handlers["Page.javascriptDialogOpening"] = r.on_dialog
    asyncio.run(r.close())
    assert r.cdp.posted == [] and r.lines == []


# ---- review R1 (= verifier V5): handler time does not count against the waiting call's timeout ---------------------
class BurstChrome(DialogChrome):
    """One click opens `n` dialogs in a row (the next opens when the previous is answered), as a click handler with
    several confirm() calls does; the click's answer comes only after the last one."""

    def __init__(self, n):
        super().__init__()
        self.left = n

    async def handler(self, ws):
        async for raw in ws:
            msg = json.loads(raw)
            self.received.append(msg)
            m, i, sid = msg["method"], msg["id"], msg.get("sessionId")
            if m == "Page.handleJavaScriptDialog":
                await ws.send(json.dumps({"id": i, "result": {}, "sessionId": sid}))
            if m == "Input.dispatchMouseEvent":
                self.pending = (i, sid)
            if m in ("Input.dispatchMouseEvent", "Page.handleJavaScriptDialog"):
                if self.left:
                    self.left -= 1
                    await ws.send(json.dumps({"method": "Page.javascriptDialogOpening", "params": DIALOG,
                                              "sessionId": sid}))
                else:
                    pi, psid = self.pending
                    await ws.send(json.dumps({"id": pi, "result": {}, "sessionId": psid}))
            else:
                await ws.send(json.dumps({"id": i, "result": {}, **({"sessionId": sid} if sid else {})}))


def test_slow_handlers_do_not_use_up_the_waiting_calls_timeout():
    async def main():
        fake = BurstChrome(2)
        async with serve(fake.handler, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            c = await cdp.CDP.connect(f"ws://127.0.0.1:{port}/devtools/browser/fake", timeout=1)
            answered = []

            async def on_dialog(params, session_id):
                await asyncio.sleep(0.6)  # a human pause longer than half the call's timeout
                await c.post("Page.handleJavaScriptDialog", {"accept": False}, session_id=session_id)
                answered.append(session_id)

            c.handlers["Page.javascriptDialogOpening"] = on_dialog
            try:
                r = await c.send("Input.dispatchMouseEvent", {"type": "mouseReleased"}, session_id="S1")
                return r, answered
            finally:
                await c.close()

    r, answered = asyncio.run(main())
    assert r == {}
    assert answered == ["S1", "S1"]


def test_timeout_still_applies_while_waiting_for_chrome():
    async def main():
        fake = BurstChrome(1)
        async with serve(fake.handler, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            c = await cdp.CDP.connect(f"ws://127.0.0.1:{port}/devtools/browser/fake", timeout=0.5)
            c.handlers["Page.javascriptDialogOpening"] = lambda p, s: asyncio.sleep(0.8)  # never answers the dialog
            try:
                with pytest.raises(TimeoutError):
                    await c.send("Input.dispatchMouseEvent", {"type": "mouseReleased"}, session_id="S1")
            finally:
                await c.close()

    asyncio.run(main())


# ---- review R5 (= verifier RV1): a page that re-asks forever still ends the call in a timeout ------------------------
def test_dialog_pauses_extend_a_call_at_most_to_twice_its_timeout():
    async def main():
        fake = BurstChrome(10**9)  # while (!confirm(…)): a new dialog every time one is answered
        async with serve(fake.handler, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            c = await cdp.CDP.connect(f"ws://127.0.0.1:{port}/devtools/browser/fake", timeout=0.5)
            answered = []

            async def on_dialog(params, session_id):
                await asyncio.sleep(0.2)
                await c.post("Page.handleJavaScriptDialog", {"accept": False}, session_id=session_id)
                answered.append(session_id)

            c.handlers["Page.javascriptDialogOpening"] = on_dialog
            t0 = time.monotonic()
            try:  # the outer 5 s guard only stops an unbounded call; send's own timeout must come first
                await asyncio.wait_for(c.send("Input.dispatchMouseEvent", {"type": "mouseReleased"}, session_id="S1"), 5)
            except TimeoutError:
                return time.monotonic() - t0, answered
            finally:
                await c.close()
            return None, answered

    secs, answered = asyncio.run(main())
    assert secs is not None and secs < 2 * 0.5 + 0.2 + 0.3, secs  # 2x the timeout, plus the last pause, plus slack
    assert len(answered) >= 3  # the pauses did extend the wait past the plain 0.5 s timeout
