"""`abx type <ref> <text>` (#164): it clicks the ref and types, so it must not press a control that takes no text, and
must not send a key when the click left focus where text cannot go (<body>, where page shortcuts listen).

A fake CDP stands in for a visible, uncovered element 7. Its answers to the two questions abx asks the page are set
per test: `refuse`, why the element itself cannot take text (asked before any input), and `focus`, where the keys
would go after the click. Main asks neither (getattr gives None), so there the click and every key go out. Which
elements Chrome refuses, and what it focuses, is proven in real Chrome by stealth-check/t_abx.py (#164 checks)."""
import asyncio

import pytest

from abx import cli, page
from abx.page import Tab

URL = "http://127.0.0.1:8771/index.html?tag=it"
BOX = (100.0, 200.0, 160.0, 30.0)


class FakeCDP:
    def __init__(self, refuse="", focus=""):
        self.answers = {getattr(page, "NO_TEXT_JS", None): refuse, getattr(page, "FOCUS_JS", None): focus,
                        page.SCROLLER_JS: None}
        self.sent = []

    async def send(self, method, params=None, session_id=None, **kw):
        params = params or {}
        self.sent.append((method, params))
        x, y, w, h = BOX
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj-{params['backendNodeId']}"}}
        if method in ("Runtime.callFunctionOn", "Runtime.evaluate"):
            js = params.get("functionDeclaration", params.get("expression"))
            return {"result": {"value": self.answers.get(js, "")}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1000, "clientHeight": 700, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": 7, "frameId": "T"}
        if method in ("Input.dispatchMouseEvent", "Input.dispatchKeyEvent"):
            return {}
        raise AssertionError(f"unexpected {method}")


class PageTab(Tab):
    async def location(self):
        return URL, "Probe page"


def run_type(monkeypatch, tmp_path, cdp, *argv):
    """`abx type e7 <argv>` against `cdp`; the act is just its function (no pacing, focus restore or settle)."""
    async def act(self, kind, fn, domain=None):
        await fn()

    async def no_sleep(_):
        pass

    monkeypatch.setattr(cli.Run, "act", act)
    monkeypatch.setattr(page.asyncio, "sleep", no_sleep)
    run = cli.Run(cli.parser().parse_args(["type", "e7", *argv]), {"ABX_HOME": str(tmp_path)})
    run.tab, run.state = PageTab(cdp, "T", "S", mouse=(500.0, 600.0)), {"snapshot": {"targetId": "T", "url": URL}}
    asyncio.run(run.cmd_type())


def presses(cdp):
    return [p for m, p in cdp.sent if m == "Input.dispatchMouseEvent" and p["type"] == "mousePressed"]


def keys(cdp):
    return [p for m, p in cdp.sent if m == "Input.dispatchKeyEvent"]


@pytest.mark.parametrize("why", ["button", "disabled input", "read-only input", "checkbox", "link"])
@pytest.mark.parametrize("clear", [[], ["--clear"]])
def test_control_that_takes_no_text_is_refused_before_any_press_or_key(monkeypatch, tmp_path, why, clear):
    cdp = FakeCDP(refuse=why)
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, "hello", *clear)
    assert str(e.value) == f"cannot type into e7 ({why})"
    assert presses(cdp) == [] and keys(cdp) == []


@pytest.mark.parametrize("where", ["body", "checkbox", "read-only input"])
@pytest.mark.parametrize("clear", [[], ["--clear"]])
def test_no_key_when_the_click_leaves_focus_where_text_cannot_go(monkeypatch, tmp_path, where, clear):
    cdp = FakeCDP(focus=where)
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, "hello", *clear)
    assert str(e.value) == f"nothing typed (focus is on {where})"
    assert len(presses(cdp)) == 1 and keys(cdp) == []


class LateFocusCDP(FakeCDP):
    """Focus reads `focus` for the first `reads` reads after the click, then is in the field: an icon that focuses its
    field from a timer or after an animation (#164 V1)."""
    def __init__(self, focus, reads):
        super().__init__(focus=focus)
        self.reads = reads

    async def send(self, method, params=None, session_id=None, **kw):
        if (params or {}).get("functionDeclaration") == page.FOCUS_JS:
            self.reads -= 1
            if self.reads < 0:
                self.answers[page.FOCUS_JS] = ""
        return await super().send(method, params, session_id, **kw)


@pytest.mark.parametrize("focus", ["body", "button"])
def test_focus_that_reaches_the_field_moments_after_the_click_gets_every_key(monkeypatch, tmp_path, focus):
    cdp = LateFocusCDP(focus, reads=3)
    run_type(monkeypatch, tmp_path, cdp, "cats")
    assert len(presses(cdp)) == 1
    assert "".join(k.get("text", "") for k in keys(cdp)) == "cats"
    focus_reads = [i for i, (_, p) in enumerate(cdp.sent) if p.get("functionDeclaration") == page.FOCUS_JS]
    first_key = next(i for i, (m, _) in enumerate(cdp.sent) if m == "Input.dispatchKeyEvent")
    assert len(focus_reads) > 3 and first_key > focus_reads[3]


def test_field_that_takes_text_is_clicked_then_typed(monkeypatch, tmp_path):
    cdp = FakeCDP()
    run_type(monkeypatch, tmp_path, cdp, "Hi there")
    assert len(presses(cdp)) == 1
    assert "".join(k.get("text", "") for k in keys(cdp)) == "Hi there"
    first_key = next(i for i, (m, _) in enumerate(cdp.sent) if m == "Input.dispatchKeyEvent")
    assert first_key > cdp.sent.index(("Input.dispatchMouseEvent", presses(cdp)[0]))
