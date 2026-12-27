"""#412: `click` and `type` on a number or search field press the field, never the buttons Chrome draws beside its
text. DOM.describeNode(depth -1, pierce) shows them in the field's user-agent shadow tree: a number field's spin
arrows (DIV id "spin") at the right end of the box, at the left end in a right-to-left field, and a search field's
clear button (DIV id "search-clear"), each beside the DIV with id "editing-view-port" that shows the text
(evidence/issues/412-number-spin-click/r1-coder/describe-fields.txt, Chrome 159). A press on the arrows steps an empty
field to 1 and a press on the clear button empties the field, before any key (r1-coder/press-buttons.txt): on main,
`type <Maximum price> 150` left 1150 and printed ok. The real-Chrome proof is stealth-check/t_abx.py "type: ... (#412)"."""
import asyncio
import random

import pytest

from abx import cli, page
from abx.page import Tab

INPUT_JS = getattr(page, "INPUT_JS", None)
URL = "http://127.0.0.1:8771/numberfield.html"
INPUT, CONTAINER, VIEW, TEXT, BUTTON = 7, 20, 21, 22, 23

# (input box, editing-view-port box, (button id, button box)) as Chrome 159 lays out numberfield.html's Quantity,
# right-to-left Price and Find fields and the shop's Maximum price field (describe-fields.txt).
LAYOUTS = {"quantity": ((84.0, 79.9, 34.7, 21.5), (88.0, 82.9, 11.7, 15.5), ("spin", (99.7, 82.9, 15.0, 15.5))),
           "shop price": ((137.0, 483.9, 72.0, 21.5), (141.0, 486.9, 49.0, 15.5), ("spin", (190.0, 486.9, 15.0, 15.5))),
           "right-to-left": ((1104.4, 154.9, 34.7, 21.5), (1123.4, 157.9, 11.7, 15.5),
                             ("spin", (1108.4, 157.9, 15.0, 15.5))),
           "search": ((55.6, 192.4, 53.3, 21.5), (59.6, 195.4, 31.8, 15.5), ("search-clear", (92.4, 198.4, 9.5, 9.5)))}


class FieldCDP:
    """Element 7 is a visible, uncovered <input> laid out as `layout` in a 1280x800 viewport, with the user-agent shadow
    tree Chrome 159 gives it (`layout` None: a plain text field, whose tree holds only the DIV with its text). Chrome
    hit-tests a point to the button, else the text, else the input whose box holds it, else <body> (1). The page
    answers INPUT_JS with true and the questions `type` asks as test_type.py's fake does."""

    def __init__(self, layout):
        box, view, (self.button, button) = layout or ((67.1, 267.4, 147.0, 21.5), None, (None, None))
        self.boxes = {n: b for n, b in ((BUTTON, button), (VIEW, view), (INPUT, box)) if b}
        self.answers = {INPUT_JS: True, page.SCROLLER_JS: None, cli.DOC_JS: [1.0, 200], page.CHIP_CARET_JS: None}
        self.sent = []

    def described(self):
        def div(n, attrs, *children):
            return {"nodeName": "DIV", "backendNodeId": n, "attributes": attrs, "children": list(children)}
        tree = div(TEXT, []) if not self.button else div(
            CONTAINER, ["id", "text-field-container", "pseudo", "-webkit-textfield-decoration-container"],
            div(VIEW, ["id", "editing-view-port"], div(TEXT, [])), div(BUTTON, ["id", self.button]))
        return {"nodeName": "INPUT", "backendNodeId": INPUT, "attributes": [],
                "shadowRoots": [{"nodeName": "#document-fragment", "backendNodeId": 30, "shadowRootType": "user-agent",
                                 "children": [tree]}]}

    def hit(self, x, y):
        return next((n for n, (bx, by, bw, bh) in self.boxes.items() if bx <= x < bx + bw and by <= y < by + bh), 1)

    async def send(self, method, params=None, session_id=None, **kw):
        params = params or {}
        self.sent.append((method, params))
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj-{params['backendNodeId']}"}}
        if method in ("Runtime.callFunctionOn", "Runtime.evaluate"):
            return {"result": {"value": self.answers.get(params.get("functionDeclaration", params.get("expression")), "")}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1280, "clientHeight": 800, "pageX": 0, "pageY": 0}}
        if method == "DOM.describeNode":
            return {"node": self.described()}
        if method == "DOM.getContentQuads":
            x, y, w, h = self.boxes[params["backendNodeId"]]
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": self.hit(params["x"], params["y"]), "frameId": "T"}
        if method in ("Input.dispatchMouseEvent", "Input.dispatchKeyEvent"):
            return {}
        raise AssertionError(f"unexpected {method}")


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    async def instant(_):
        pass
    monkeypatch.setattr(page.asyncio, "sleep", instant)


def pressed(cdp):
    """What Chrome hit-tests at each press and release: the button, the field (its text or its padding), or else."""
    names = {BUTTON: cdp.button, VIEW: "field", INPUT: "field"}
    return [(p["type"], names.get(cdp.hit(p["x"], p["y"]), "outside")) for m, p in cdp.sent
            if m == "Input.dispatchMouseEvent" and p["type"] != "mouseMoved"]


@pytest.mark.parametrize("seed", range(20))
@pytest.mark.parametrize("layout", LAYOUTS.values(), ids=LAYOUTS)
def test_click_on_a_field_never_presses_the_buttons_beside_its_text(layout, seed):
    cdp = FieldCDP(layout)
    tab = Tab(cdp, "T", "S")
    tab.rng = random.Random(seed)
    asyncio.run(tab.click_node(INPUT))
    assert pressed(cdp) == [("mousePressed", "field"), ("mouseReleased", "field")]


@pytest.mark.parametrize("seed", range(5))
def test_click_on_a_plain_text_field_presses_inside_its_box(seed):
    cdp = FieldCDP(None)
    tab = Tab(cdp, "T", "S")
    tab.rng = random.Random(seed)
    asyncio.run(tab.click_node(INPUT))
    assert pressed(cdp) == [("mousePressed", "field"), ("mouseReleased", "field")]


class PageTab(Tab):
    async def location(self):
        return URL, "numberfield"


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize("layout", LAYOUTS.values(), ids=LAYOUTS)
def test_type_into_a_field_presses_it_off_its_buttons_then_types_every_key(monkeypatch, tmp_path, layout, seed):
    async def act(self, kind, fn, domain=None):
        await fn()

    cdp = FieldCDP(layout)
    monkeypatch.setattr(cli.Run, "act", act)
    run = cli.Run(cli.parser().parse_args(["type", "e7", "150"]), {"ABX_HOME": str(tmp_path)})
    run.tab = PageTab(cdp, "T", "S", mouse=(500.0, 600.0))
    run.tab.rng = random.Random(seed)
    run.state = {"snapshot": {"targetId": "T", "url": URL, "doc": 1.0}}
    asyncio.run(run.cmd_type())
    assert pressed(cdp) == [("mousePressed", "field"), ("mouseReleased", "field")]
    assert "".join(p.get("text", "") for m, p in cdp.sent if m == "Input.dispatchKeyEvent") == "150"


# V412-1: v412.html's number fields 10 px and 18 px wide, as Chrome 159 lays them out (evidence/issues/
# 412-number-spin-click/rf1-coder/describe-tiny.txt). The arrows leave the first a text area with no width and cover
# the rest of its text line, so any press there steps the value; the second keeps a text area 3 px wide.
NARROWER = ((112.8, 317.6, 18.0, 21.5), (116.8, 320.6, 0.0, 15.5), ("spin", (116.8, 320.6, 15.0, 15.5)))
NARROW = ((121.7, 351.1, 26.0, 21.5), (125.7, 354.1, 3.0, 15.5), ("spin", (128.7, 354.1, 15.0, 15.5)))


def inputs(cdp):
    return [(m, p) for m, p in cdp.sent if m.startswith("Input.")]


@pytest.mark.parametrize("seed", range(5))
def test_click_on_a_field_narrower_than_its_arrows_is_refused_before_any_input(seed):
    cdp = FieldCDP(NARROWER)
    tab = Tab(cdp, "T", "S")
    tab.rng = random.Random(seed)
    with pytest.raises(page.NotClickable):
        asyncio.run(tab.click_node(INPUT))
    assert inputs(cdp) == []


def test_type_into_a_field_narrower_than_its_arrows_fails_and_sends_no_input(monkeypatch, tmp_path):
    async def act(self, kind, fn, domain=None):
        await fn()

    cdp = FieldCDP(NARROWER)
    monkeypatch.setattr(cli.Run, "act", act)
    run = cli.Run(cli.parser().parse_args(["type", "e7", "7"]), {"ABX_HOME": str(tmp_path)})
    run.tab = PageTab(cdp, "T", "S", mouse=(500.0, 600.0))
    run.tab.rng = random.Random(0)
    run.state = {"snapshot": {"targetId": "T", "url": URL, "doc": 1.0}}
    with pytest.raises(cli.Fail):
        asyncio.run(run.cmd_type())
    assert inputs(cdp) == []


def test_hover_on_a_field_narrower_than_its_arrows_moves_over_it_and_presses_nothing():
    cdp = FieldCDP(NARROWER)
    tab = Tab(cdp, "T", "S")
    tab.rng = random.Random(0)
    asyncio.run(tab.hover_node(INPUT))
    (x, y, w, h), last = NARROWER[0], inputs(cdp)[-1][1]
    assert {p["type"] for _, p in inputs(cdp)} == {"mouseMoved"}
    assert x <= last["x"] < x + w and y <= last["y"] < y + h


@pytest.mark.parametrize("seed", range(5))
def test_click_on_a_field_with_a_text_area_3_px_wide_presses_that_area(seed):
    cdp = FieldCDP(NARROW)
    tab = Tab(cdp, "T", "S")
    tab.rng = random.Random(seed)
    asyncio.run(tab.click_node(INPUT))
    assert pressed(cdp) == [("mousePressed", "field"), ("mouseReleased", "field")]
