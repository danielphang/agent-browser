"""#347 `abx drag <ref> --to <ref> | --by <dx> <dy>`: the click's guarded path to the source, a press there, moves with
the left button held along a curve to the drop point, and a release there. Each test runs the whole act on a fake
Chrome that answers the calls the guards make, with no sleeps; a drag's timing is `human.mouse_path`'s
(test_human.py)."""
import asyncio
import json
import math

import pytest

from abx import cli, page
from abx.page import STYLE_JS, Tab

URL, ORIGIN = "http://shop.example/drag.html", 1765200000000.0
VIEW = (1000.0, 700.0)
SOURCE, TARGET = 7, 9
BOXES = {SOURCE: [100.0, 400.0, 400.0, 40.0], TARGET: [100.0, 200.0, 400.0, 40.0]}


class FakeChrome:
    """One tab (target T, session S) showing URL, its source and target elements at BOXES. `style` is what STYLE_JS
    says of the source, `disabled` what DISABLED_JS says, `html5` whether HTML5_DRAG_JS finds it in a draggable=true
    element. With `taken`, the page gets a pointercancel once a move goes out with the button held, as when Chrome
    starts its own drag of a link under the pointer."""

    def __init__(self, style="", disabled="", html5=False, taken=False):
        self.style, self.disabled, self.html5, self.taken = style, disabled, html5, taken
        self.boxes = {k: list(v) for k, v in BOXES.items()}
        self.sent, self.cancelled = [], False

    def at(self, x, y):
        return next((n for n, (bx, by, bw, bh) in self.boxes.items() if bx <= x < bx + bw and by <= y < by + bh), 1)

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        params = params or {}
        self.sent.append((method, params))
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": URL}]}
        if method in ("Emulation.setFocusEmulationEnabled", "Page.enable"):
            return {}
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": VIEW[0], "clientHeight": VIEW[1], "pageX": 0, "pageY": 0}}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"obj-{params['backendNodeId']}"}}
        if method == "DOM.getContentQuads":
            x, y, w, h = self.boxes[params["backendNodeId"]]
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]] if w else []}
        if method == "DOM.getNodeForLocation":
            return {"backendNodeId": self.at(params["x"], params["y"]), "frameId": "T"}
        if method == "Input.dispatchMouseEvent":
            if self.taken and params["type"] == "mouseMoved" and params["buttons"]:
                self.cancelled = True
            return {}
        if method == "Runtime.callFunctionOn":
            fn = params["functionDeclaration"]
            value = (self.style if fn == STYLE_JS else self.disabled if fn == page.DISABLED_JS
                     else self.html5 if fn == page.HTML5_DRAG_JS else None)
            return {"result": {"value": value}}
        if method == "Runtime.evaluate":
            expr = params["expression"]
            value = {cli.DOC_JS: [ORIGIN, 200], "[location.href, document.title]": [URL, "Drag"],
                     f"[document.title, {page.FRAMES_JS}]": ["Drag", []]}.get(expr)
            if expr == page.DRAG_TAKEN_JS:
                value = self.cancelled
            return {"result": {"value": value}}
        raise AssertionError(f"unexpected {method}")

    async def close(self):
        pass


def drag(monkeypatch, tmp_path, fake, *args, snapshot_target="T"):
    """Run `abx drag e7 <args>` on `fake` with the whole act (real pacing on tmp_path/pacing.json); its error or None."""
    async def nothing(*a, **k):
        pass

    monkeypatch.setattr(cli.Run, "settle", nothing)
    monkeypatch.setattr(page.asyncio, "sleep", nothing)
    monkeypatch.setattr(cli.chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(cli.chrome, "restore_front", lambda front, port: None)
    run = cli.Run(cli.parser().parse_args(["drag", f"e{SOURCE}", *args]), {"ABX_HOME": str(tmp_path)})
    run.cdp, run.tab = fake, Tab(fake, "T", "S", mouse=(600.0, 650.0))
    run.state = {"snapshot": {"targetId": snapshot_target, "doc": ORIGIN}}
    try:
        asyncio.run(run.cmd_drag())
    except cli.Fail as e:
        return e
    return None


def mouse(fake):
    return [p for m, p in fake.sent if m == "Input.dispatchMouseEvent"]


def inside(point, box):
    return box[0] <= point[0] < box[0] + box[2] and box[1] <= point[1] < box[1] + box[3]


def phases(fake):
    """(moves before the press, the press, moves with the button held, the release, events after it)."""
    ev = mouse(fake)
    down = next(i for i, e in enumerate(ev) if e["type"] == "mousePressed")
    up = next(i for i, e in enumerate(ev) if e["type"] == "mouseReleased")
    return ev[:down], ev[down], ev[down + 1:up], ev[up], ev[up + 1:]


def off_chord(points):
    """The largest distance of `points` from the straight line between the first and the last."""
    (x0, y0), (x1, y1) = points[0], points[-1]
    return max(abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / math.hypot(x1 - x0, y1 - y0) for x, y in points)


def test_drag_by_presses_the_source_moves_with_the_button_held_and_releases_by_the_delta(monkeypatch, tmp_path):
    fake = FakeChrome()
    assert drag(monkeypatch, tmp_path, fake, "--by", "200", "-150") is None
    before, press, held, release, after = phases(fake)
    assert before and all(e["type"] == "mouseMoved" and e["buttons"] == 0 for e in before)
    start = (press["x"], press["y"])
    assert (before[-1]["x"], before[-1]["y"]) == start and inside(start, BOXES[SOURCE])
    assert (press["button"], press["buttons"], press["clickCount"]) == ("left", 1, 1)
    assert len(held) >= 10 and all((e["type"], e["button"], e["buttons"]) == ("mouseMoved", "left", 1) for e in held)
    end = (start[0] + 200, start[1] - 150)
    assert (held[-1]["x"], held[-1]["y"]) == end
    assert ((release["x"], release["y"]), release["button"], release["buttons"]) == (end, "left", 0)
    assert after == []
    assert off_chord([start] + [(e["x"], e["y"]) for e in held]) > 1


def test_drag_to_releases_on_a_point_inside_the_target(monkeypatch, tmp_path):
    fake = FakeChrome()
    assert drag(monkeypatch, tmp_path, fake, "--to", f"e{TARGET}") is None
    _, press, held, release, _ = phases(fake)
    assert inside((press["x"], press["y"]), BOXES[SOURCE])
    assert len(held) >= 10 and inside((release["x"], release["y"]), BOXES[TARGET])
    assert (held[-1]["x"], held[-1]["y"]) == (release["x"], release["y"])


def test_drag_by_presses_where_the_drop_point_stays_in_the_viewport(monkeypatch, tmp_path):
    """The source spans x 100 to 500. A drag 300 px left fits in the viewport only from x 300 or more, so the press
    goes there, every time."""
    for i in range(20):
        fake = FakeChrome()
        assert drag(monkeypatch, tmp_path / str(i), fake, "--by", "-300", "0") is None  # its own pacing.json
        _, press, _, release, _ = phases(fake)
        assert press["x"] >= 300 and inside((press["x"], press["y"]), BOXES[SOURCE])
        assert 0 <= release["x"] < VIEW[0]


def test_drag_refuses_a_drop_point_outside_the_viewport_and_presses_nothing(monkeypatch, tmp_path):
    fake = FakeChrome()
    err = drag(monkeypatch, tmp_path, fake, "--by", "0", "800")
    assert err is not None and str(err).startswith("drag: the drop point ")
    assert "outside the viewport (1000x700)" in str(err)
    assert all(e["type"] == "mouseMoved" and e["buttons"] == 0 for e in mouse(fake))


def test_drag_to_a_target_off_screen_is_refused_and_presses_nothing(monkeypatch, tmp_path):
    fake = FakeChrome()
    fake.boxes[TARGET] = [100.0, 900.0, 400.0, 40.0]  # below the 700 px viewport
    err = drag(monkeypatch, tmp_path, fake, "--to", f"e{TARGET}")
    assert err is not None and str(err).startswith("drag: ")
    assert all(e["type"] == "mouseMoved" and e["buttons"] == 0 for e in mouse(fake))


def test_drag_refuses_an_html5_drag_source_before_any_input_or_pacing(monkeypatch, tmp_path):
    fake = FakeChrome(html5=True)
    err = drag(monkeypatch, tmp_path, fake, "--by", "0", "-100")
    assert str(err) == "drag: this page uses HTML5 drag-and-drop, which abx does not drive"
    assert mouse(fake) == []
    assert not (tmp_path / "pacing.json").exists() or "shop.example" not in (tmp_path / "pacing.json").read_text()


def test_drag_that_chrome_takes_for_its_own_drag_fails(monkeypatch, tmp_path):
    """A link or an image under the pointer: Chrome starts its own drag of it and the page gets a pointercancel and no
    release, so the drag did not reach the page as one."""
    fake = FakeChrome(taken=True)
    err = drag(monkeypatch, tmp_path, fake, "--by", "0", "-100")
    assert err is not None and str(err).startswith("drag: Chrome ")
    assert [e["type"] for e in mouse(fake)].count("mousePressed") == 1


def test_a_drag_that_chrome_does_not_take_reports_nothing_extra(monkeypatch, tmp_path):
    fake = FakeChrome(taken=False)
    assert drag(monkeypatch, tmp_path, fake, "--by", "0", "-100") is None


@pytest.mark.parametrize("fake, why", [(FakeChrome(style="hidden"), "not clickable (hidden)"),
                                       (FakeChrome(disabled="disabled"), "not clickable (disabled)")])
def test_drag_refuses_a_source_click_would_refuse_and_presses_nothing(monkeypatch, tmp_path, fake, why):
    assert str(drag(monkeypatch, tmp_path, fake, "--by", "0", "-100")) == why
    assert all(e["type"] == "mouseMoved" for e in mouse(fake))


def test_drag_refuses_a_stale_ref(monkeypatch, tmp_path):
    fake = FakeChrome()
    assert str(drag(monkeypatch, tmp_path, fake, "--by", "0", "-100", snapshot_target="OTHER")) == \
        "stale ref, run snapshot"
    assert mouse(fake) == []


def test_a_drag_is_one_paced_act(monkeypatch, tmp_path):
    """Pacing counts the whole press, move and release as one act on the page's site."""
    fake = FakeChrome()
    assert drag(monkeypatch, tmp_path, fake, "--by", "0", "-100") is None
    hist = json.loads((tmp_path / "pacing.json").read_text())["hist"]
    assert list(hist) == ["shop.example"] and len(hist["shop.example"]) == 1


# ---- parser -------------------------------------------------------------------------------------------------------------
def test_drag_parses_a_target_ref_or_a_delta():
    a = cli.parser().parse_args(["drag", "e7", "--to", "f2e9"])
    assert (a.ref, str(a.to), a.by) == (7, "f2e9", None)
    a = cli.parser().parse_args(["drag", "e7", "--by", "-200", "40.5"])
    assert (a.ref, a.to, a.by) == (7, None, [-200.0, 40.5])
    assert cli.parser().parse_args(["drag", "e7", "--by", "1", "2", "--dialog", "accept"]).dialog == "accept"


@pytest.mark.parametrize("argv", [["drag", "e7"], ["drag", "e7", "--to", "e9", "--by", "1", "2"],
                                  ["drag", "e7", "--by", "1"], ["drag", "300,200", "--by", "1", "2"],
                                  ["drag", "e7", "--to", "300,200"]])
def test_drag_usage_errors(argv):
    with pytest.raises(SystemExit) as e:
        cli.parser().parse_args(argv)
    assert e.value.code == 2


# ---- the drop target: released over the part of it that shows, refused when it is covered (V347-1) ---------------------
BANNER, BELOW = 11, 12


class DropChrome(FakeChrome):
    """FakeChrome whose target sits inside the boxes `clips` (CLIPS_JS rows [x, y, w, h, wheel], innermost first) and
    under `banner` ([x, y, w, h]), if any. The hit test finds the target only where it shows: the banner over it, else
    BELOW where its clips hide it. COVER_JS on the target calls any other hit a div."""

    def __init__(self, clips=(), banner=None):
        super().__init__()
        self.clips, self.banner = [list(c) for c in clips], banner
        if banner:
            self.boxes[BANNER] = list(banner)

    def at(self, x, y):
        if self.banner and inside((x, y), self.banner):
            return BANNER
        hit = super().at(x, y)
        return BELOW if hit == TARGET and not all(inside((x, y), c) for c in self.clips) else hit

    async def send(self, method, params=None, **kw):
        if method == "Accessibility.getFullAXTree":
            return {"nodes": []}
        if method == "Runtime.callFunctionOn" and params["objectId"] == f"obj-{TARGET}":
            fn = params["functionDeclaration"]
            if fn in (page.CLIPS_JS, page.COVER_JS):
                self.sent.append((method, params))
                return {"result": {"value": self.clips if fn == page.CLIPS_JS else "covered by div"}}
        return await super().send(method, params, **kw)


def test_drag_to_a_target_under_a_banner_is_refused_and_presses_nothing(monkeypatch, tmp_path):
    """`click` refuses an element under a banner; a release there would land on the banner, so `drag --to` refuses it."""
    fake = DropChrome(banner=[50.0, 150.0, 600.0, 120.0])
    err = drag(monkeypatch, tmp_path, fake, "--to", f"e{TARGET}")
    assert str(err) == f"drag: the drop target e{TARGET} is not clickable (covered by div); nothing was pressed"
    assert all(e["type"] == "mouseMoved" and e["buttons"] == 0 for e in mouse(fake))


def test_drag_to_a_target_its_scroll_box_half_hides_releases_on_the_half_that_shows(monkeypatch, tmp_path):
    """The target spans y 200 to 240 and its scroll box ends at y 220: every release lands on the target."""
    for i in range(20):
        fake = DropChrome(clips=[[50.0, 100.0, 600.0, 120.0, True]])
        assert drag(monkeypatch, tmp_path / str(i), fake, "--to", f"e{TARGET}") is None
        _, _, _, release, _ = phases(fake)
        assert fake.at(release["x"], release["y"]) == TARGET


def test_drag_to_a_target_its_scroll_box_hides_is_refused_and_presses_nothing(monkeypatch, tmp_path):
    fake = DropChrome(clips=[[50.0, 100.0, 600.0, 80.0, True]])  # ends at y 180, above the target
    err = drag(monkeypatch, tmp_path, fake, "--to", f"e{TARGET}")
    assert str(err) == f"drag: the drop target e{TARGET} is not clickable (off-screen); nothing was pressed"
    assert all(e["type"] == "mouseMoved" and e["buttons"] == 0 for e in mouse(fake))


def test_drag_to_a_target_half_under_a_banner_releases_on_the_half_that_shows(monkeypatch, tmp_path):
    """The target spans y 200 to 240 and a banner covers it down to y 220: every release lands on the target."""
    for i in range(20):
        fake = DropChrome(banner=[50.0, 150.0, 600.0, 70.0])
        assert drag(monkeypatch, tmp_path / str(i), fake, "--to", f"e{TARGET}") is None
        _, _, _, release, _ = phases(fake)
        assert fake.at(release["x"], release["y"]) == TARGET


def test_drag_to_a_target_a_banner_covers_but_for_a_strip_releases_on_the_strip(monkeypatch, tmp_path):
    """The banner covers the target down to y 234 of its 200 to 240, below every point a first try can take."""
    for i in range(20):
        fake = DropChrome(banner=[50.0, 150.0, 600.0, 84.0])
        assert drag(monkeypatch, tmp_path / str(i), fake, "--to", f"e{TARGET}") is None
        _, _, _, release, _ = phases(fake)
        assert fake.at(release["x"], release["y"]) == TARGET
