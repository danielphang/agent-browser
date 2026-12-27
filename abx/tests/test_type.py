"""`abx type <ref> <text>` (#164): it clicks the ref and types, so it must not press a control that takes no text, and
must not send a key when the click left focus where text cannot go (<body>, where page shortcuts listen).

A fake CDP stands in for a visible, uncovered element 7. Its answers to the two questions abx asks the page are set
per test: `refuse`, why the element itself cannot take text (asked before any input), and `focus`, where the keys
would go after the click. Main asks neither (getattr gives None), so there the click and every key go out. Which
elements Chrome refuses, and what it focuses, is proven in real Chrome by stealth-check/t_abx.py (#164 checks)."""
import asyncio
import calendar
import types

import pytest

from abx import cli, page
from abx import human
from abx.page import Tab

URL = "http://127.0.0.1:8771/index.html?tag=it"
BOX = (100.0, 200.0, 160.0, 30.0)


class FakeCDP:
    def __init__(self, refuse="", focus=""):
        self.answers = {getattr(page, "NO_TEXT_JS", None): refuse, getattr(page, "FOCUS_JS", None): focus,
                        page.SCROLLER_JS: None}
        self.answers[cli.DOC_JS] = [1.0, 200]
        self.answers[getattr(page, "CHIP_CARET_JS", None)] = None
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
    run.tab, run.state = PageTab(cdp, "T", "S", mouse=(500.0, 600.0)), {"snapshot": {"targetId": "T", "url": URL, "doc": 1.0}}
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


# ---- #170: append to what the field holds; keys before the text held like press's ----------------------------------
# A third question to the page: which chord takes the caret to the end of the text the focused field already holds,
# '' when it holds none (END_KEY_JS). Main asks no such question, so there no key goes out before the text.
END_KEY = getattr(page, "END_KEY_JS", None)


def end_key_cdp(answer, cls=FakeCDP):
    cdp = cls()
    cdp.answers[END_KEY] = answer
    return cdp


def before_text(sent_keys):
    """The key events sent after the click and before the first character of the text."""
    return sent_keys[:next(i for i, k in enumerate(sent_keys) if k.get("text"))]


@pytest.mark.parametrize("chord, key, command", [
    ("Meta+ArrowRight", "ArrowRight", "moveToRightEndOfLine"),  # a one-line field
    ("Meta+ArrowDown", "ArrowDown", "moveToEndOfDocument")])  # a textarea or contenteditable
def test_field_holding_text_gets_the_chord_to_its_end_then_the_text(monkeypatch, tmp_path, chord, key, command):
    cdp = end_key_cdp(chord)
    run_type(monkeypatch, tmp_path, cdp, " near me")
    assert [(k["type"], k["key"], k["modifiers"], k.get("commands")) for k in before_text(keys(cdp))] == [
        ("rawKeyDown", "Meta", 4, None), ("rawKeyDown", key, 4, [command]), ("keyUp", key, 4, None),
        ("keyUp", "Meta", 0, None)]
    assert "".join(k.get("text", "") for k in keys(cdp)) == " near me"
    first_key = next(i for i, (m, _) in enumerate(cdp.sent) if m == "Input.dispatchKeyEvent")
    assert len(presses(cdp)) == 1 and first_key > cdp.sent.index(("Input.dispatchMouseEvent", presses(cdp)[0]))


def test_empty_field_gets_only_the_text_keys(monkeypatch, tmp_path):
    cdp = end_key_cdp("")
    run_type(monkeypatch, tmp_path, cdp, "hi there")
    assert before_text(keys(cdp)) == []
    assert {k["key"] for k in keys(cdp)} == set("hi there")


def test_clear_selects_all_and_deletes_without_moving_to_the_end(monkeypatch, tmp_path):
    cdp = end_key_cdp("Meta+ArrowRight")
    run_type(monkeypatch, tmp_path, cdp, "abc", "--clear")
    assert [(k["type"], k["code"], k.get("commands")) for k in before_text(keys(cdp))] == [
        ("rawKeyDown", "MetaLeft", None), ("rawKeyDown", "KeyA", ["selectAll"]), ("keyUp", "KeyA", None),
        ("keyUp", "MetaLeft", None), ("rawKeyDown", "Backspace", None), ("keyUp", "Backspace", None)]
    assert "".join(k.get("text", "") for k in keys(cdp)) == "abc"


class ClockedCDP(FakeCDP):
    """FakeCDP on a clock that only abx's sleeps move: `keyed` holds (ms, key event) for each key Chrome got."""
    def __init__(self):
        super().__init__()
        self.ms, self.keyed = 0.0, []

    async def send(self, method, params=None, session_id=None, **kw):
        if method == "Input.dispatchKeyEvent":
            self.keyed.append((self.ms, params))
        return await super().send(method, params, session_id, **kw)


def run_type_clocked(monkeypatch, tmp_path, cdp, *argv):
    """run_type, with each sleep moving cdp's clock instead of returning at once."""
    async def act(self, kind, fn, domain=None):
        await fn()

    async def sleep(s):
        cdp.ms += s * 1000

    monkeypatch.setattr(cli.Run, "act", act)
    monkeypatch.setattr(page.asyncio, "sleep", sleep)
    run = cli.Run(cli.parser().parse_args(["type", "e7", *argv]), {"ABX_HOME": str(tmp_path)})
    run.tab, run.state = PageTab(cdp, "T", "S", mouse=(500.0, 600.0)), {"snapshot": {"targetId": "T", "url": URL, "doc": 1.0}}
    asyncio.run(run.cmd_type())


@pytest.mark.parametrize("argv, answer, codes", [
    (["--clear"], "", ["MetaLeft", "KeyA", "KeyA", "MetaLeft", "Backspace", "Backspace"]),
    ([], "Meta+ArrowRight", ["MetaLeft", "ArrowRight", "ArrowRight", "MetaLeft"]),
    ([], "Meta+ArrowDown", ["MetaLeft", "ArrowDown", "ArrowDown", "MetaLeft"])])
def test_keys_before_the_text_are_held_50_to_120_ms_like_press(monkeypatch, tmp_path, argv, answer, codes):
    """TELLS C6 and DESIGN-abx.md: a key is held 50-120 ms; `press` sends each chord key 50-120 ms after the last."""
    cdp = end_key_cdp(answer, ClockedCDP)
    run_type_clocked(monkeypatch, tmp_path, cdp, "xyz", *argv)
    first = next(i for i, (_, k) in enumerate(cdp.keyed) if k.get("text"))
    timed = cdp.keyed[:first]
    assert [k["code"] for _, k in timed] == codes
    gaps = [round(b - a, 6) for (a, _), (b, _) in zip(timed, timed[1:])]
    assert all(50 <= g <= 120 for g in gaps), gaps


# ---- #283: a date or time field's keys go to the part the click lands on ---------------------------------------------
# Chrome draws a date or time <input>'s parts in its user-agent shadow tree: each part a role=spinbutton element with
# its own box, separators between them, the picker button (role=button) after them, as DOM.describeNode(depth -1,
# pierce) shows (evidence/issues/283-date-field-type/r1-coder/probe-describe.txt). A click on a part focuses it and the
# keys fill the parts from there, so "01/15/2028" typed from the Day part sets 152028-12-01 (r1-coder/main-repro.txt).
# A fourth question to the page: is the node such a field (DATE_FIELD_JS)? Then the press lands in its first shown
# part, left of the 20-80% band of the input's box that a press on the whole box lands in.
DATE_FIELD = getattr(page, "DATE_FIELD_JS", None)
SEPARATOR = ["pseudo", "-webkit-datetime-edit-text"]
DATE_PARTS = [(35, ["role", "spinbutton", "aria-label", "Month"], (104.0, 204.0, 24.0, 22.0)),
              (36, SEPARATOR, (128.0, 204.0, 8.0, 22.0)),
              (37, ["role", "spinbutton", "aria-label", "Day"], (136.0, 204.0, 24.0, 22.0)),
              (38, SEPARATOR, (160.0, 204.0, 8.0, 22.0)),
              (39, ["role", "spinbutton", "aria-label", "Year"], (168.0, 204.0, 48.0, 22.0))]
TIME_PARTS = [(45, ["role", "spinbutton", "aria-label", "Hours"], (104.0, 204.0, 24.0, 22.0)),
              (46, SEPARATOR, (128.0, 204.0, 8.0, 22.0)),
              (47, ["role", "spinbutton", "aria-label", "Minutes"], (136.0, 204.0, 24.0, 22.0)),
              (48, SEPARATOR, (160.0, 204.0, 8.0, 22.0)),
              (49, ["role", "spinbutton", "aria-label", "AM/PM"], (168.0, 204.0, 30.0, 22.0))]
PICKER = (40, ["role", "button", "title", "Show date picker"], (236.0, 207.0, 16.0, 16.0))


class DateFieldCDP(FakeCDP):
    """Element 7 (BOX) is an <input type=`kind`> with `parts` (backend id, attributes, box) and the picker button.
    Chrome hit-tests a point to the part or picker whose box holds it, else to the input."""
    def __init__(self, kind, parts):
        super().__init__()
        self.answers[DATE_FIELD] = True
        self.kind, self.parts = kind, parts + [PICKER]
        self.chrome = ChromeParts(self)

    def described(self):
        """DOM.describeNode(7, depth -1, pierce) as Chrome 158 answers it (probe-describe.txt, Tee date)."""
        def el(n, attrs, *children):
            return {"nodeName": "SPAN" if "spinbutton" in attrs else "DIV", "backendNodeId": n, "attributes": attrs,
                    "children": list(children)}
        *fields, (n, attrs, _) = self.parts
        wrapper = el(34, ["pseudo", "-webkit-datetime-edit-fields-wrapper"], *[el(i, a) for i, a, _ in fields])
        container = el(32, ["pseudo", "-internal-datetime-container"],
                       el(33, ["pseudo", "-webkit-datetime-edit", "id", "date-time-edit"], wrapper), el(n, attrs))
        return {"nodeName": "INPUT", "backendNodeId": 7, "attributes": ["type", self.kind],
                "shadowRoots": [{"nodeName": "#document-fragment", "backendNodeId": 31, "shadowRootType": "user-agent",
                                 "children": [container]}]}

    async def send(self, method, params=None, session_id=None, **kw):
        params = params or {}
        boxes = {n: box for n, _, box in self.parts}
        if method == "DOM.describeNode":
            self.sent.append((method, params))
            return {"node": self.described()}
        if method == "DOM.getContentQuads" and params["backendNodeId"] in boxes:
            self.sent.append((method, params))
            x, y, w, h = boxes[params["backendNodeId"]]
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            self.sent.append((method, params))
            hit = next((n for n, (x, y, w, h) in boxes.items()
                        if x <= params["x"] < x + w and y <= params["y"] < y + h), 7)
            return {"backendNodeId": hit, "frameId": "T"}
        if method == "Input.dispatchMouseEvent" and params["type"] == "mousePressed":
            self.chrome.press(params["x"], params["y"])
        if method == "Input.dispatchKeyEvent":
            self.chrome.key(params)
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == PARTS:
            self.sent.append((method, params))
            return {"result": {"value": self.chrome.read()}}
        return await super().send(method, params, session_id, **kw)


@pytest.mark.parametrize("kind, parts, text", [("date", DATE_PARTS, "01/15/2028"), ("time", TIME_PARTS, "01:15 PM")])
@pytest.mark.parametrize("clear", [[], ["--clear"]])
def test_date_or_time_field_is_pressed_in_its_first_part_then_typed(monkeypatch, tmp_path, kind, parts, text, clear):
    cdp = DateFieldCDP(kind, parts)
    run_type(monkeypatch, tmp_path, cdp, text, *clear)
    x, y, w, h = parts[0][2]
    assert [(x <= p["x"] < x + w, y <= p["y"] < y + h) for p in presses(cdp)] == [(True, True)], presses(cdp)
    assert "".join(k.get("text", "") for k in keys(cdp)) == text
    first_key = next(i for i, (m, _) in enumerate(cdp.sent) if m == "Input.dispatchKeyEvent")
    assert first_key > cdp.sent.index(("Input.dispatchMouseEvent", presses(cdp)[0]))


class HiddenPartsCDP(DateFieldCDP):
    """DateFieldCDP whose parts in `hidden` the page styled display:none (::-webkit-datetime-edit-month-field): no box,
    and STYLE_JS calls them hidden (r1-verifier/edge/www/edge.html, Nomonth date)."""
    def __init__(self, kind, parts, hidden):
        super().__init__(kind, parts)
        self.hidden = hidden

    async def send(self, method, params=None, session_id=None, **kw):
        params = params or {}
        if method == "DOM.getContentQuads" and params["backendNodeId"] in self.hidden:
            self.sent.append((method, params))
            return {"quads": []}
        if (method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.STYLE_JS
                and params["objectId"] in {f"obj-{n}" for n in self.hidden}):
            self.sent.append((method, params))
            return {"result": {"value": "hidden"}}
        return await super().send(method, params, session_id, **kw)


# Month hidden, so Day takes its place: left of the 20-80% band a click on the whole box lands in.
NOMONTH_PARTS = [DATE_PARTS[0],
                 (37, DATE_PARTS[2][1], (104.0, 204.0, 24.0, 22.0)),
                 (38, SEPARATOR, (128.0, 204.0, 8.0, 22.0)),
                 (39, DATE_PARTS[4][1], (136.0, 204.0, 48.0, 22.0))]


def test_date_field_whose_first_part_is_hidden_is_pressed_in_its_first_shown_part(monkeypatch, tmp_path):
    """r1-verifier/edge/main/edge.txt: main sets 2029-01-16 from "16/2029" when the page hides the Month part."""
    cdp = HiddenPartsCDP("date", NOMONTH_PARTS, {35})
    run_type(monkeypatch, tmp_path, cdp, "16/2029", "--clear")
    x, y, w, h = NOMONTH_PARTS[1][2]
    assert [(x <= p["x"] < x + w, y <= p["y"] < y + h) for p in presses(cdp)] == [(True, True)], presses(cdp)
    assert "".join(k.get("text", "") for k in keys(cdp)) == "16/2029"


class RebuiltPartsCDP(DateFieldCDP):
    """DateFieldCDP whose page rebuilds the input's parts when `rebuild` runs: the same boxes under new backend ids,
    and the old ids gone from the document. The input itself stays, so its ref is still good."""
    def __init__(self, kind, parts):
        super().__init__(kind, parts)
        self.gone = set()

    def rebuild(self):
        self.gone |= {n for n, _, _ in self.parts}
        self.parts = [(n + 100, attrs, box) for n, attrs, box in self.parts]

    async def send(self, method, params=None, session_id=None, **kw):
        if method == "DOM.resolveNode" and params["backendNodeId"] in self.gone:
            raise cli.CDPError("DOM.resolveNode: No node with given id found")
        return await super().send(method, params, session_id, **kw)


def test_date_field_rebuilt_while_the_act_waits_its_turn_is_still_pressed_in_its_first_part(monkeypatch, tmp_path):
    """#313 (#283 review R3): the pacer can hold an act for seconds before its first input. A page that rebuilds the
    field's parts in that wait leaves the agent's ref good, so `type` still presses the first part and types."""
    cdp = RebuiltPartsCDP("date", DATE_PARTS)

    async def act(self, kind, fn, domain=None):  # the pacer's wait, then the act
        cdp.rebuild()
        await fn()

    async def no_sleep(_):
        pass

    monkeypatch.setattr(cli.Run, "act", act)
    monkeypatch.setattr(page.asyncio, "sleep", no_sleep)
    run = cli.Run(cli.parser().parse_args(["type", "e7", "01/15/2028", "--clear"]), {"ABX_HOME": str(tmp_path)})
    run.tab, run.state = PageTab(cdp, "T", "S", mouse=(500.0, 600.0)), {"snapshot": {"targetId": "T", "url": URL, "doc": 1.0}}
    asyncio.run(run.cmd_type())
    x, y, w, h = DATE_PARTS[0][2]
    assert [(x <= p["x"] < x + w, y <= p["y"] < y + h) for p in presses(cdp)] == [(True, True)], presses(cdp)
    assert "".join(k.get("text", "") for k in keys(cdp)) == "01/15/2028"


def test_date_field_with_no_part_is_pressed_in_its_box_then_typed(monkeypatch, tmp_path):
    cdp = DateFieldCDP("date", [])
    run_type(monkeypatch, tmp_path, cdp, "01/15/2028", "--clear")
    x, y, w, h = BOX
    assert [(x <= p["x"] < x + w, y <= p["y"] < y + h) for p in presses(cdp)] == [(True, True)], presses(cdp)
    assert "".join(k.get("text", "") for k in keys(cdp)) == "01/15/2028"


@pytest.mark.parametrize("kind, parts", [("date", DATE_PARTS), ("time", TIME_PARTS)])
@pytest.mark.parametrize("clear", [[], ["--clear"]])
def test_date_or_time_field_that_shows_no_part_is_refused_before_any_input(monkeypatch, tmp_path, kind, parts, clear):
    """#312: a page that hides every part (::-webkit-datetime-edit{display:none}) leaves a click on the box no part to
    focus, and the keys change nothing: main printed `ok` and kept the value
    (evidence/issues/312-date-field-no-part/r1-coder/repro/repro-main.txt)."""
    cdp = HiddenPartsCDP(kind, parts, {n for n, _, _ in parts})
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, "01/15/2028", *clear)
    assert str(e.value) == "cannot type into e7 (date or time field shows no part)"
    assert [m for m, _ in cdp.sent if m.startswith("Input.")] == []


def test_hidden_date_field_is_refused_as_hidden(monkeypatch, tmp_path):
    """A date field the page hides as a whole (opacity 0, or 0 px tall) hides its parts too. `type` names the field
    hidden, as `click` does and as main did (evidence/issues/312-date-field-no-part/r1-coder/repro/main-vs-branch.txt,
    Gone date), before any input."""
    cdp = HiddenPartsCDP("date", DATE_PARTS, {7} | {n for n, _, _ in DATE_PARTS})
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, "01/15/2028", "--clear")
    assert str(e.value) == "not clickable (hidden)"
    assert [m for m, _ in cdp.sent if m.startswith("Input.")] == []


class SpinbuttonDateFieldCDP(DateFieldCDP):
    """DateFieldCDP whose page gave the input itself role=spinbutton. Chrome lists the input's own attributes in its
    describeNode answer (evidence/issues/346-range-thumb-click/r1-coder/describe-range.txt)."""
    def described(self):
        node = super().described()
        node["attributes"] += ["role", "spinbutton"]
        return node


def test_date_field_whose_own_role_is_spinbutton_is_pressed_in_its_first_part(monkeypatch, tmp_path):
    """#346 r1-review R346-1, the same walk as a range's thumb: the input's own role must not stand in for a part."""
    cdp = SpinbuttonDateFieldCDP("date", DATE_PARTS)
    run_type(monkeypatch, tmp_path, cdp, "01/15/2028", "--clear")
    x, y, w, h = DATE_PARTS[0][2]
    assert [(x <= p["x"] < x + w, y <= p["y"] < y + h) for p in presses(cdp)] == [(True, True)], presses(cdp)
    assert "".join(k.get("text", "") for k in keys(cdp)) == "01/15/2028"


# ---- #311: a separator in the text moves to the next part when Chrome did not ----------------------------------------
# Chrome leaves a date or time part by itself only once the part is full: a number part after as many digits as its
# largest value has, or when one more digit would pass that value (it then shows that largest value: "15" makes a Month
# 12); a named part (type=month's Month, AM/PM) never.
# So "03/2028" left the Year alone and "2029 10" made the Year 202910 (main: r1-coder/probe/steps1.txt). Separator keys
# move nothing; ArrowRight moves to the next part, and from the last part nowhere. Each part shows its value in
# aria-valuenow and aria-valuetext, and the input's user-agent shadow root knows the focused part
# (evidence/issues/311-month-datetime-type/r1-coder/probe/steps2.txt, Chrome 158 after each key). A fifth question to
# the page: PARTS_JS, run on a part, answers [the focused part's index among the parts, each part's [aria-label,
# aria-valuenow, aria-valuetext]]. ChromeParts plays those parts for DateFieldCDP.
PARTS = getattr(page, "PARTS_JS", None)
NUMBER_PARTS = {"Month": (1, 12), "Day": (1, 31), "Year": (1, 275760), "Hours": (1, 12), "Minutes": (0, 59)}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


class ChromeParts:
    """The spinbutton parts of a DateFieldCDP's field as Chrome keeps them: the focused one (-1: none), each one's
    value, and what was typed into the focused one since it took focus. A press on a shown part focuses it."""
    def __init__(self, cdp):
        self.cdp, self.at, self.typed, self.values = cdp, -1, "", {}

    def spins(self):
        """[(backend id, aria-label, box, shown)] of each spinbutton part, in order."""
        hidden = getattr(self.cdp, "hidden", set())
        return [(n, attrs[attrs.index("aria-label") + 1], box, n not in hidden)
                for n, attrs, box in self.cdp.parts if "spinbutton" in attrs]

    def names(self, label):
        return ["AM", "PM"] if label == "AM/PM" else MONTHS if (label, self.cdp.kind) == ("Month", "month") else None

    def focus(self, i):
        self.at, self.typed = i, ""

    def press(self, x, y):
        hit = [i for i, (_, _, (bx, by, w, h), shown) in enumerate(self.spins())
               if shown and bx <= x < bx + w and by <= y < by + h]
        if hit:
            self.focus(hit[0])

    def move(self):
        later = [i for i, (*_, shown) in enumerate(self.spins()) if i > self.at and shown]
        if later:
            self.focus(later[0])

    def key(self, ev):
        if self.at >= 0 and ev["type"] == "rawKeyDown" and ev["key"] == "ArrowRight":
            self.move()
        if self.at < 0 or not ev.get("text"):
            return
        label = self.spins()[self.at][1]
        if names := self.names(label):  # type-ahead: a name the letters begin, else the number the digits make
            self.typed += ev["text"]
            want = self.typed.strip().casefold()
            hit = next((i for i, name in enumerate(names, 1) if name.casefold().startswith(want)), None)
            if hit is None and want.isdecimal() and 1 <= int(want) <= len(names):
                hit = int(want)
            if hit:
                self.values[self.at] = hit
        elif ev["text"].isdecimal():
            low, high = NUMBER_PARTS[label]
            typed = self.typed + ev["text"]
            self.typed, self.values[self.at] = typed, min(int(typed), high) if int(typed) >= low else None
            if label == "Hours" and not low <= int(typed) <= high:
                self.values[self.at] = int(typed) % 12 or 12
                if int(typed) > high:
                    self.values.update({i: 2 for i, (_, name, _, _) in enumerate(self.spins()) if name == "AM/PM"})
            if len(typed) == len(str(high)) or int(typed) * 10 > high:
                self.move()

    def read(self):
        """PARTS_JS's answer."""
        out = []
        for i, (_, label, _, _) in enumerate(self.spins()):
            value, names = self.values.get(i), self.names(label)
            out.append([label, None if value is None else str(value),
                        None if value is None else names[value - 1] if names else str(value)])
        return [self.at, out]


def shown(cdp):
    """{aria-label: aria-valuenow} of each part of the field."""
    return {label: now for label, now, _ in cdp.chrome.read()[1]}


MONTH_PARTS = [(55, ["role", "spinbutton", "aria-label", "Month"], (104.0, 204.0, 60.0, 22.0)),
               (56, SEPARATOR, (164.0, 204.0, 6.0, 22.0)),
               (57, ["role", "spinbutton", "aria-label", "Year"], (170.0, 204.0, 48.0, 22.0))]
DATETIME_PARTS = [(65, ["role", "spinbutton", "aria-label", "Month"], (104.0, 204.0, 12.0, 22.0)),
                  (66, SEPARATOR, (116.0, 204.0, 4.0, 22.0)),
                  (67, ["role", "spinbutton", "aria-label", "Day"], (120.0, 204.0, 12.0, 22.0)),
                  (68, SEPARATOR, (132.0, 204.0, 4.0, 22.0)),
                  (69, ["role", "spinbutton", "aria-label", "Year"], (136.0, 204.0, 24.0, 22.0)),
                  (70, SEPARATOR, (160.0, 204.0, 4.0, 22.0)),
                  (71, ["role", "spinbutton", "aria-label", "Hours"], (164.0, 204.0, 12.0, 22.0)),
                  (72, SEPARATOR, (176.0, 204.0, 4.0, 22.0)),
                  (73, ["role", "spinbutton", "aria-label", "Minutes"], (180.0, 204.0, 12.0, 22.0)),
                  (74, SEPARATOR, (192.0, 204.0, 4.0, 22.0)),
                  (75, ["role", "spinbutton", "aria-label", "AM/PM"], (196.0, 204.0, 20.0, 22.0))]


@pytest.mark.parametrize("kind, parts, text, want", [
    ("month", MONTH_PARTS, "03/2028", {"Month": "3", "Year": "2028"}),
    ("month", MONTH_PARTS, "March 2028", {"Month": "3", "Year": "2028"}),
    ("datetime-local", DATETIME_PARTS, "02/16/2029 10:30 AM",
     {"Month": "2", "Day": "16", "Year": "2029", "Hours": "10", "Minutes": "30", "AM/PM": "1"}),
    ("datetime-local", DATETIME_PARTS, "02/16/2029, 10:30 PM",
     {"Month": "2", "Day": "16", "Year": "2029", "Hours": "10", "Minutes": "30", "AM/PM": "2"}),
    ("date", DATE_PARTS, "1/5/2028", {"Month": "1", "Day": "5", "Year": "2028"})])
@pytest.mark.parametrize("clear", [[], ["--clear"]])
def test_each_part_the_text_names_lands_in_its_own_part(monkeypatch, tmp_path, kind, parts, text, want, clear):
    """The issue's month and datetime-local texts, and a Month of 1 that does not fill its part."""
    cdp = DateFieldCDP(kind, parts)
    run_type(monkeypatch, tmp_path, cdp, text, *clear)
    assert shown(cdp) == want
    assert "".join(k.get("text", "") for k in keys(cdp)) == text


@pytest.mark.parametrize("kind, parts, text", [("date", DATE_PARTS, "02/16/2029"), ("time", TIME_PARTS, "10:30 PM"),
                                               ("datetime-local", DATETIME_PARTS, "02162029")])
def test_text_whose_parts_fill_themselves_gets_only_its_own_keys(monkeypatch, tmp_path, kind, parts, text):
    cdp = DateFieldCDP(kind, parts)
    run_type(monkeypatch, tmp_path, cdp, text)
    assert [(k["type"], k["key"]) for k in keys(cdp)] == [(e["type"], e["key"]) for c in text
                                                          for e in human.char_key_events(c)]


@pytest.mark.parametrize("kind, parts, text, error", [
    ("date", DATE_PARTS, "16/02/2029", 'the Month part of e7 shows "12" after "16" was typed into it'),
    ("datetime-local", DATETIME_PARTS, "021620291030AM",
     'the Minutes part of e7 shows "0" after "0AM" was typed into it')])
def test_part_that_does_not_show_what_was_typed_into_it_fails(monkeypatch, tmp_path, kind, parts, text, error):
    """A day typed first, and the issue's text with no separator (its Year takes 202910): exit 1, never `ok`."""
    cdp = DateFieldCDP(kind, parts)
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, text, "--clear")
    assert str(e.value) == error


def test_text_with_more_parts_than_the_field_fails_before_typing_them(monkeypatch, tmp_path):
    cdp = DateFieldCDP("date", DATE_PARTS)
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, "02/16/2029 10:30", "--clear")
    assert str(e.value) == 'e7 has no part after Year for "10:30"'
    assert "".join(k.get("text", "") for k in keys(cdp)) == "02/16/2029 "
    assert shown(cdp) == {"Month": "2", "Day": "16", "Year": "2029"}


def test_field_whose_parts_all_hidden_fails_before_any_key(monkeypatch, tmp_path):
    """The page hides every part (::-webkit-datetime-edit display:none): the press focuses none (#283 r2 verifier,
    Noedit date: main and #283 both print ok and the date stays as it was)."""
    cdp = HiddenPartsCDP("date", DATE_PARTS, {35, 37, 39})
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, "02/16/2029", "--clear")
    assert str(e.value) == "cannot type into e7 (date or time field shows no part)"
    assert "".join(k.get("text", "") for k in keys(cdp)) == ""


# ---- #311 r1 verifier: letters a number part drops, the dots of a.m., and a field the parts leave with no value -------
# Chrome drops a letter typed into a number part ("Week 05, 2028" reads the label Chrome draws before Week), and a named
# part keeps its name through the dots of "a.m."; main sets 2028-W05 and 10:30 from these texts with `ok`
# (evidence/issues/311-month-datetime-type/r1-verifier/probe/main-vs-branch.txt). The parts can each show what they took
# while the input has no value: a day past its month's end, or an empty part the text never named. Chrome then answers
# validity.badInput true (rf1-coder/probe/badinput-branch.txt). A sixth question to the page: BAD_INPUT_JS, run on the
# input. ValueCDP answers it from ChromeParts.
NUMBER_PARTS["Week"] = (1, 53)
WEEK_PARTS = [(85, ["role", "spinbutton", "aria-label", "Week"], (104.0, 204.0, 24.0, 22.0)),
              (86, SEPARATOR, (128.0, 204.0, 8.0, 22.0)),
              (87, ["role", "spinbutton", "aria-label", "Year"], (136.0, 204.0, 48.0, 22.0))]
BAD_INPUT = getattr(page, "BAD_INPUT_JS", None)


@pytest.mark.parametrize("kind, parts, text, want", [
    ("week", WEEK_PARTS, "W05 2028", {"Week": "5", "Year": "2028"}),
    ("week", WEEK_PARTS, "Week 05, 2028", {"Week": "5", "Year": "2028"}),
    ("week", WEEK_PARTS, "W5 2028", {"Week": "5", "Year": "2028"}),
    ("time", TIME_PARTS, "10:30 a.m.", {"Hours": "10", "Minutes": "30", "AM/PM": "1"}),
    ("time", TIME_PARTS, "1:15 P.M.", {"Hours": "1", "Minutes": "15", "AM/PM": "2"}),
    ("time", TIME_PARTS, "1:5 pm", {"Hours": "1", "Minutes": "5", "AM/PM": "2"})])
def test_letters_a_number_part_drops_and_dotted_am_pm_land_in_their_parts(monkeypatch, tmp_path, kind, parts, text,
                                                                          want):
    cdp = DateFieldCDP(kind, parts)
    run_type(monkeypatch, tmp_path, cdp, text, "--clear")
    assert shown(cdp) == want
    assert "".join(k.get("text", "") for k in keys(cdp)) == text


def test_letters_a_number_part_drops_with_no_digit_after_them_fail(monkeypatch, tmp_path):
    """A time field with seconds takes "10:30 PM" as 10:30:<seconds> AM on main, with `ok`: PM went into Seconds."""
    cdp = DateFieldCDP("datetime-local", DATETIME_PARTS)
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, "02/16/2029 PM", "--clear")
    assert str(e.value) == 'the Hours part of e7 shows "" after "PM" was typed into it'


class ValueCDP(DateFieldCDP):
    """DateFieldCDP whose input answers BAD_INPUT_JS as Chrome does: true when some part has a value and the parts make
    no value (a part is empty, or the day is past its month's end)."""
    async def send(self, method, params=None, session_id=None, **kw):
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == BAD_INPUT:
            self.sent.append((method, params))
            now = {label: value and int(value) for label, value, _ in self.chrome.read()[1]}
            whole = None not in now.values() and now.get("Day", 1) <= calendar.monthrange(now.get("Year", 1),
                                                                                         now.get("Month", 1))[1]
            return {"result": {"value": not whole and any(v is not None for v in now.values())}}
        return await super().send(method, params, session_id, **kw)


@pytest.mark.parametrize("kind, parts, text", [("date", DATE_PARTS, "02/31/2029"),
                                               ("datetime-local", DATETIME_PARTS, "02/16/2029 10:30")])
def test_field_whose_parts_make_no_value_fails_after_the_last_key(monkeypatch, tmp_path, kind, parts, text):
    cdp = ValueCDP(kind, parts)
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, text)
    assert str(e.value).startswith(f'e7 has no value after "{text}"'), str(e.value)
    assert "".join(k.get("text", "") for k in keys(cdp)) == text


def test_field_whose_parts_make_a_value_prints_ok(monkeypatch, tmp_path):
    cdp = ValueCDP("date", DATE_PARTS)
    run_type(monkeypatch, tmp_path, cdp, "02/28/2029", "--clear")
    assert shown(cdp) == {"Month": "2", "Day": "28", "Year": "2029"}


def test_empty_text_with_clear_is_not_held_to_a_value(monkeypatch, tmp_path):
    """Chrome's Backspace empties only the focused part, so `type <ref> "" --clear` leaves the input with no value and
    badInput true (rf1-coder/probe/badinput-branch.txt, Vtime); main prints ok there, and so does the branch."""
    cdp = ValueCDP("date", DATE_PARTS)
    cdp.chrome.values = {1: 16, 2: 2029}
    run_type(monkeypatch, tmp_path, cdp, "", "--clear")
    assert [k["key"] for k in keys(cdp) if k["type"] == "rawKeyDown"] == ["Meta", "a", "Backspace"]


# ---- #311 r2 review R311-r2-1: a 24-hour hour typed into a 12-hour Hours part ---------------------------------------
# Chrome 158 takes "13" in a 12-hour Hours part as 1 and sets AM/PM to PM, and "0" or "00" as 12 with AM/PM left as it
# was: from 07:05, "13:15" and "00:30" set 13:15 and 00:30; from 19:05, "00:30" sets 12:30
# (evidence/issues/311-month-datetime-type/c2-coder/probe/repro-branch.txt, repro-pm-branch.txt). Main printed ok for
# each. ChromeParts plays this for an Hours part that takes a number outside 1-12. AM/PM is value 1 for AM, 2 for PM.
@pytest.mark.parametrize("kind, parts, text, was, want", [
    ("time", TIME_PARTS, "13:15", {2: 1}, {"Hours": "1", "Minutes": "15", "AM/PM": "2"}),
    ("time", TIME_PARTS, "00:30", {2: 1}, {"Hours": "12", "Minutes": "30", "AM/PM": "1"}),
    ("time", TIME_PARTS, "0:30", {2: 1}, {"Hours": "12", "Minutes": "30", "AM/PM": "1"}),
    ("time", TIME_PARTS, "13:15 PM", {2: 1}, {"Hours": "1", "Minutes": "15", "AM/PM": "2"}),
    ("time", TIME_PARTS, "13:15", {2: 2}, {"Hours": "1", "Minutes": "15", "AM/PM": "2"}),
    ("datetime-local", DATETIME_PARTS, "02/16/2029 13:15", {5: 1},
     {"Month": "2", "Day": "16", "Year": "2029", "Hours": "1", "Minutes": "15", "AM/PM": "2"})])
def test_24_hour_time_into_a_12_hour_field_prints_ok(monkeypatch, tmp_path, kind, parts, text, was, want):
    cdp = DateFieldCDP(kind, parts)
    cdp.chrome.values = dict(was)
    run_type(monkeypatch, tmp_path, cdp, text, "--clear")
    assert shown(cdp) == want
    assert "".join(k.get("text", "") for k in keys(cdp)) == text


@pytest.mark.parametrize("text, was, error", [
    ("00:30", {2: 2}, 'the Hours part of e7 shows "12" after "00" was typed into it'),
    ("13:15 AM", {2: 1}, 'the Hours part of e7 shows "1" after "13" was typed into it'),
    ("00:30 PM", {2: 1}, 'the Hours part of e7 shows "12" after "00" was typed into it')])
def test_24_hour_time_the_field_shows_at_another_hour_fails(monkeypatch, tmp_path, text, was, error):
    """From 19:05, "00:30" sets 12:30 (repro-pm-branch.txt). "13:15 AM" sets 01:15 and "00:30 PM" sets 12:30."""
    cdp = DateFieldCDP("time", TIME_PARTS)
    cdp.chrome.values = dict(was)
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, text, "--clear")
    assert str(e.value) == error


def test_field_whose_press_leaves_no_part_focused_fails_before_any_key(monkeypatch, tmp_path):
    """A page that moves focus from the pressed part to an element where keys may go: no part has focus, so the
    keys of the text would go elsewhere."""
    cdp = DateFieldCDP("date", DATE_PARTS)
    cdp.chrome.press = lambda x, y: None
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, "02/16/2029", "--clear")
    assert str(e.value) == 'no part of e7 has focus (typed "")'
    assert "".join(k.get("text", "") for k in keys(cdp)) == ""


# ---- #345: `type --settle` waits for the page to settle after the last key, as `press` does --------------------------
# The page shows its suggestions 900 ms after the last key Chrome got (a debounce, then a fetch), on a clock only abx's
# sleeps move. Main has no --settle (usage error); without it, type ends at its last key, as on main.
class SuggestCDP(ClockedCDP):
    """ClockedCDP whose page answers settle's poll with more text once 900 ms have passed since the last key; `polls`
    holds the clock time of each poll."""
    def __init__(self):
        super().__init__()
        self.polls = []

    def shown_at(self):
        return self.keyed[-1][0] + 900

    async def send(self, method, params=None, session_id=None, **kw):
        if (params or {}).get("expression") == page.SETTLE_JS:
            self.sent.append((method, params))
            self.polls.append(self.ms)
            shown = self.ms >= self.shown_at()
            return {"result": {"value": [URL, 60 if shown else 20, "complete", 2 if shown else 1]}}
        return await super().send(method, params, session_id, **kw)


def run_type_settling(monkeypatch, tmp_path, cdp, *argv):
    """run_type_clocked, with Tab.settle's clock on cdp's clock too."""
    monkeypatch.setattr(page, "time", types.SimpleNamespace(monotonic=lambda: cdp.ms / 1000))
    run_type_clocked(monkeypatch, tmp_path, cdp, *argv)


def test_settle_reads_the_page_after_the_last_key_until_it_shows_the_suggestions(monkeypatch, tmp_path):
    cdp = SuggestCDP()
    run_type_settling(monkeypatch, tmp_path, cdp, "San F", "--settle")
    assert "".join(k.get("text", "") for _, k in cdp.keyed) == "San F" and len(presses(cdp)) == 1
    last_input = max(i for i, (m, _) in enumerate(cdp.sent) if m.startswith("Input."))
    first_poll = next(i for i, (_, p) in enumerate(cdp.sent) if p.get("expression") == page.SETTLE_JS)
    assert first_poll > last_input
    assert cdp.polls[-1] >= cdp.shown_at(), (cdp.polls, cdp.shown_at())


@pytest.mark.parametrize("after_ms", [1250, 1500])
def test_settle_waits_for_suggestions_shown_up_to_1_5_s_after_the_last_key(monkeypatch, tmp_path, after_ms):
    class LateSuggestCDP(SuggestCDP):
        def shown_at(self):
            return self.keyed[-1][0] + after_ms
    cdp = LateSuggestCDP()
    run_type_settling(monkeypatch, tmp_path, cdp, "San F", "--settle")
    assert cdp.polls[-1] >= cdp.shown_at(), ([round(p - cdp.keyed[-1][0]) for p in cdp.polls], after_ms)


def test_without_settle_nothing_reaches_chrome_after_the_last_key(monkeypatch, tmp_path):
    cdp = SuggestCDP()
    run_type_settling(monkeypatch, tmp_path, cdp, "San F")
    assert "".join(k.get("text", "") for _, k in cdp.keyed) == "San F"
    assert cdp.sent[-1] == ("Input.dispatchKeyEvent", cdp.keyed[-1][1]) and cdp.polls == []


# ---- #228: a click on a mention chip can leave the caret where no key inserts text -----------------------------------
# A fifth question to the page, asked after the end chord: the focused editor's text when its caret sits in a
# contenteditable=false part, such as a mention chip, else None (CHIP_CARET_JS). The keys go out either way. Asked again
# after them, the same text means no key landed. Main asks no such question.
CHIP_CARET = getattr(page, "CHIP_CARET_JS", None)


class ChipCDP(FakeCDP):
    """The click put the caret in a chip of an editor that reads `Hi @Bob`. Chrome inserts no key there; a page that
    inserts each key itself (`inserts`) appends the key's text."""
    def __init__(self, inserts):
        super().__init__()
        self.inserts = inserts
        self.answers[CHIP_CARET] = "Hi @Bob"

    async def send(self, method, params=None, session_id=None, **kw):
        if method == "Input.dispatchKeyEvent" and self.inserts:
            self.answers[CHIP_CARET] += (params or {}).get("text", "")
        return await super().send(method, params, session_id, **kw)


@pytest.mark.parametrize("clear", [[], ["--clear"]])
def test_keys_that_leave_a_chip_editor_unchanged_are_reported_as_nothing_typed(monkeypatch, tmp_path, clear):
    cdp = ChipCDP(inserts=False)
    with pytest.raises(cli.Fail) as e:
        run_type(monkeypatch, tmp_path, cdp, " yo", *clear)
    assert str(e.value) == "nothing typed (focus is on a part of the field that takes no text)"
    assert "".join(k.get("text", "") for k in keys(cdp)) == " yo"


def test_a_page_that_inserts_the_keys_itself_with_the_caret_in_a_chip_gets_them_typed(monkeypatch, tmp_path):
    cdp = ChipCDP(inserts=True)
    run_type(monkeypatch, tmp_path, cdp, " yo")
    assert "".join(k.get("text", "") for k in keys(cdp)) == " yo"
