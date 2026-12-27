"""Tab.move_to (#183): every mouseMoved it sends stays inside the viewport Page.getLayoutMetrics reports (the page sees
no document mouseleave), and a click where the pointer already rests sends no mouseMoved at all."""
import asyncio
import json
import random

import pytest

from abx import chrome, cli, page
from abx.page import Tab

VW, VH = 1000, 700


class FakeCDP:
    def __init__(self):
        self.sent = []

    async def send(self, method, params=None, session_id=None, **kw):
        self.sent.append((method, params or {}))
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": VW, "clientHeight": VH, "pageX": 0, "pageY": 0}}
        if method == "Input.dispatchMouseEvent":
            return {}
        raise AssertionError(f"unexpected {method}")


def mouse_events(cdp):
    return [p for m, p in cdp.sent if m == "Input.dispatchMouseEvent"]


def test_moves_between_top_bar_links_stay_inside_viewport():
    cdp = FakeCDP()
    tab = Tab(cdp, "T", "S", mouse=(60.0, 12.0))
    tab.rng = random.Random(0)

    async def go():
        for x in (940.0, 60.0, 940.0, 60.0):
            await tab.move_to(x, 12.0, 400)
    asyncio.run(go())
    pts = [(e["x"], e["y"]) for e in mouse_events(cdp)]
    assert len(pts) >= 40
    assert all(0 <= x < VW and 0 <= y < VH for x, y in pts), [p for p in pts if not 0 <= p[1] < VH][:3]
    assert tab.mouse == (60.0, 12.0)


def test_click_where_pointer_rests_sends_no_move():
    cdp = FakeCDP()
    tab = Tab(cdp, "T", "S", mouse=(640.0, 500.0))
    asyncio.run(tab.click_at(640.0, 500.0))
    ev = mouse_events(cdp)
    assert [e["type"] for e in ev] == ["mousePressed", "mouseReleased"]
    assert all((e["x"], e["y"]) == (640.0, 500.0) for e in ev)


# ---- whole commands: a page that loaded under the resting pointer (#183 r1 verifier V1) ------------------------------
URL = "http://127.0.0.1:8783/topbar.html"


class Chrome(FakeCDP):
    """FakeCDP behind whole commands on one tab at URL, each run as cli.main runs it (Run.main, then Run.close), so the
    agent state file carries the pointer from one command to the next. `doc` is the page's performance.timeOrigin: a
    new value is a page that loaded since the last command."""

    def __init__(self):
        super().__init__()
        self.doc, self.handlers = 1.0, {}

    async def send(self, method, params=None, session_id=None, **kw):
        if method in ("Page.getLayoutMetrics", "Input.dispatchMouseEvent"):
            return await super().send(method, params)
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": URL}]}
        if method == "Target.createTarget":
            return {"targetId": "T"}
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "Runtime.evaluate":
            values = {cli.DOC_JS: [self.doc, 200], "[location.href, document.title]": [URL, "topbar"],
                      f"[document.title, {page.FRAMES_JS}]": ["topbar", []]}
            return {"result": {"value": values.get(params["expression"])}}
        return {}

    async def attach(self, target_id):
        return "S"

    async def close(self):
        pass


@pytest.fixture
def tab(monkeypatch):
    fake = Chrome()

    async def connect(url, **kw):
        return fake

    async def instant(*a, **k):
        pass
    monkeypatch.setattr(chrome, "ensure", lambda port, profile: "ws://fake")
    monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    monkeypatch.setattr(cli.CDP, "connect", connect)
    monkeypatch.setattr(cli.Run, "settle", instant)
    monkeypatch.setattr(page.asyncio, "sleep", instant)
    return fake


def pointer_input(home, fake, *argv):
    """`abx <argv>` (must exit 0): where each mouseMoved it sent went, and where it pressed."""
    n = len(fake.sent)
    run = cli.Run(cli.parser().parse_args(argv), {"ABX_HOME": str(home), "ABX_PORT": "9399"})
    run.state_path.parent.mkdir(parents=True, exist_ok=True)

    async def go():
        try:
            return await run.main()
        finally:
            await run.close()
    lines, code = asyncio.run(go())
    assert code == 0, lines
    ev = [p for m, p in fake.sent[n:] if m == "Input.dispatchMouseEvent"]
    return ([(e["x"], e["y"]) for e in ev if e["type"] == "mouseMoved"],
            [(e["x"], e["y"]) for e in ev if e["type"] == "mousePressed"])


def test_click_where_pointer_rests_on_the_same_page_sends_no_move(tmp_path, tab):
    moves, presses = pointer_input(tmp_path, tab, "click", "300,200")
    assert len(moves) >= 10 and presses == [(300, 200)]
    assert pointer_input(tmp_path, tab, "click", "300,200") == ([], [(300, 200)])


def test_click_where_pointer_rests_on_a_page_loaded_under_it_arrives_first(tmp_path, tab):
    """`click x,y`, a navigation, `click x,y` again (evidence/issues/183-mouse-path-viewport/r1-verifier/rest-nav-*).
    The new page never saw the pointer, so a mousedown with no mousemove before it is a teleport (TELLS C2): the
    pointer arrives from nearby, through distinct pixels inside the viewport. After that, this page has seen it rest."""
    pointer_input(tmp_path, tab, "click", "300,200")
    tab.doc = 2.0
    assert pointer_input(tmp_path, tab, "open", URL) == ([], [])
    moves, presses = pointer_input(tmp_path, tab, "click", "300,200")
    assert presses == [(300, 200)] and moves[-1] == (300, 200)
    assert len(moves) >= 10 and len({(int(x), int(y)) for x, y in moves}) >= 10, moves
    assert all(0 <= x < VW and 0 <= y < VH for x, y in moves)
    assert pointer_input(tmp_path, tab, "click", "300,200") == ([], [(300, 200)])



# ---- scroll wheels where `hover` left the pointer, else mid-page (#288) ----------------------------------------------
class Hoverable(Chrome):
    """Chrome with one element, e7, a 160x40 box at (20, 600), outside the viewport's central half, that the last
    snapshot read on this document and the hit test finds at every point."""

    async def send(self, method, params=None, session_id=None, **kw):
        if method == "DOM.resolveNode":
            return {"object": {"objectId": "obj-7"}}
        if method == "Runtime.callFunctionOn":
            return {"result": {"value": None}}
        if method == "DOM.getContentQuads":
            return {"quads": [[20, 600, 180, 600, 180, 640, 20, 640]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": 7, "frameId": "T"}
        return await super().send(method, params, session_id, **kw)


@pytest.fixture
def hoverable(tab, tmp_path, monkeypatch):
    fake = Hoverable()

    async def connect(url, **kw):
        return fake
    monkeypatch.setattr(cli.CDP, "connect", connect)
    path = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(tmp_path), "ABX_PORT": "9399"}).state_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"targetId": "T", "snapshot": {"targetId": "T", "url": URL, "doc": fake.doc}}))
    return fake


def wheel_input(home, fake, *argv):
    """`abx <argv>` (must exit 0): where each mouseMoved it sent went, and each mouseWheel's (x, y, deltaY)."""
    n = len(fake.sent)
    moves, _ = pointer_input(home, fake, *argv)
    return moves, [(e["x"], e["y"], e["deltaY"]) for m, e in fake.sent[n:]
                   if m == "Input.dispatchMouseEvent" and e["type"] == "mouseWheel"]


def in_central_half(x, y):
    return abs(x - VW / 2) <= VW / 4 and abs(y - VH / 2) <= VH / 4


def test_scroll_after_hover_wheels_where_hover_left_the_pointer(tmp_path, hoverable):
    """`hover` a row of a list in its own pane, then `scroll`: the wheel goes over that row with no move, so the pane
    scrolls and a map beside it is not wheeled (evidence/issues/288-scroll-keep-pointer). So does the next scroll."""
    moves, _ = pointer_input(tmp_path, hoverable, "hover", "e7")
    rest = moves[-1]
    assert 20 <= rest[0] <= 180 and 600 <= rest[1] <= 640
    for px in ("600", "300"):
        moves, wheels = wheel_input(tmp_path, hoverable, "scroll", "down", px)
        assert moves == []
        assert {(x, y) for x, y, _ in wheels} == {rest} and sum(d for *_, d in wheels) == pytest.approx(int(px))


def test_scroll_after_a_click_wheels_mid_page_not_where_the_click_left_the_pointer(tmp_path, tab):
    """A click leaves the pointer on what it clicked: a section of a scrolling sidebar, a focused number field that
    steps on a wheel. A wheel there scrolls the sidebar or changes the number instead of the page
    (r1-coder/after-act-keep-pointer.txt), so `scroll` moves into the middle of the page first, as before #288."""
    pointer_input(tmp_path, tab, "click", "100,600")
    moves, wheels = wheel_input(tmp_path, tab, "scroll", "up", "600")
    assert moves and in_central_half(*moves[-1])
    assert {(x, y) for x, y, _ in wheels} == {moves[-1]} and sum(d for *_, d in wheels) == pytest.approx(-600)


def test_scroll_after_hover_on_a_page_loaded_since_wheels_mid_page(tmp_path, hoverable):
    """The page that was hovered is gone: what lies under the pointer now was never pointed at."""
    pointer_input(tmp_path, hoverable, "hover", "e7")
    hoverable.doc = 2.0
    pointer_input(tmp_path, hoverable, "open", URL)
    moves, wheels = wheel_input(tmp_path, hoverable, "scroll", "down", "600")
    assert moves and in_central_half(*moves[-1])
    assert {(x, y) for x, y, _ in wheels} == {moves[-1]}


def test_scroll_with_no_saved_pointer_moves_into_the_middle_of_the_page_then_wheels_there(tmp_path, tab):
    moves, wheels = wheel_input(tmp_path, tab, "scroll", "down", "600")
    assert in_central_half(*moves[-1])
    assert {(x, y) for x, y, _ in wheels} == {moves[-1]}


@pytest.mark.parametrize("why", ["page", "focused", "frame"])
def test_scroll_after_hover_wheels_mid_page_unless_over_a_pane_clear_of_the_focus(tmp_path, hoverable, monkeypatch, why):
    """`type` 12 into a number field leaves it focused, and Chrome steps a focused number field on a wheel over it.
    After `hover` on that field (r1-verifier/vrepro-branch.txt case E), or on a point above it that the wheel scrolls it
    under (rf1-coder/repro-firstfix.txt cases G and P1), a wheel from where the hover left the pointer stepped 12 to 5,
    6 or 7. So `scroll` keeps that point only over a pane that does not hold the focused element. Where a wheel there
    scrolls the page itself (`page`), or a pane holding the focused field (`focused`), or the point is in an iframe
    (`frame`, not judged), the pointer moves into the middle of the page first, as with no hover."""
    pointer_input(tmp_path, hoverable, "hover", "e7")
    send = hoverable.send

    async def page_says(method, params=None, session_id=None, **kw):
        if method == "DOM.getNodeForLocation" and why == "frame":
            return {"backendNodeId": 9, "frameId": "F1"}
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.OFF_PANE_JS:
            return {"result": {"value": why}}
        return await send(method, params, session_id, **kw)
    monkeypatch.setattr(hoverable, "send", page_says)
    moves, wheels = wheel_input(tmp_path, hoverable, "scroll", "down", "600")
    assert moves and in_central_half(*moves[-1])
    assert {(x, y) for x, y, _ in wheels} == {moves[-1]} and sum(d for *_, d in wheels) == pytest.approx(600)
