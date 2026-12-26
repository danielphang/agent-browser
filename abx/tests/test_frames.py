"""#9: snapshot and act inside iframes, in-process (same-site) and out-of-process (cross-site).
A fake Chrome stands in for the browser; the real-Chrome proof is stealth-check/t_abx.py on frames.html.
Shapes (Iframe AX nodes, DOM.describeNode frameId, iframe targets, local OOPIF quads, hit tests) are from the spike,
evidence/issues/9-iframes/r1-coder/spike-1.txt and spike-2.txt."""
import asyncio
import json
import re
import subprocess
import time

import pytest

from abx import cli, page
from abx.cdp import CDPError
from abx.page import Tab

MAIN_URL = "http://127.0.0.1:8771/frames.html"
SAME_URL = "http://127.0.0.1:8771/frame.html?name=same"
CROSS_URL = "http://localhost:8771/frame.html?name=cross"
CAPTCHA_URL = "https://www.google.com/recaptcha/api2/anchor?k=x"


def n(nid, role, name, backend, children=(), url=None):
    node = {"nodeId": str(nid), "ignored": False, "role": {"type": "role", "value": role},
            "name": {"type": "computedString", "value": name}, "childIds": [str(c) for c in children],
            "backendDOMNodeId": backend}
    if url:
        node["properties"] = [{"name": "url", "value": {"type": "string", "value": url}}]
    return node


# main frame: a button and two iframes (AX role "Iframe", backend id = the <iframe> element)
MAIN = [n(1, "RootWebArea", "Frames", 2, [2, 3, 4], MAIN_URL), n(2, "button", "Top button", 7),
        n(3, "Iframe", "Same-origin frame", 14), n(4, "Iframe", "Cross-site frame", 15)]
# in-process child FA: its backend ids share the renderer with the main frame
SAME = [n(1, "RootWebArea", "Frame", 4, [2, 3], SAME_URL), n(2, "button", "same frame button", 9),
        n(3, "textbox", "same frame field", 3)]
# out-of-process child FB: its own renderer, so its backend ids collide with the main frame's (3, 7, ...)
CROSS = [n(1, "RootWebArea", "Frame", 2, [2, 3, 4], CROSS_URL), n(2, "button", "cross frame button", 3),
         n(3, "textbox", "cross frame field", 7), n(4, "Iframe", "captcha", 5)]
CAPTCHA = [n(1, "RootWebArea", "reCAPTCHA", 1, [2], CAPTCHA_URL), n(2, "checkbox", "I'm not a robot", 4)]

# owner <iframe> content boxes in their parent's viewport; quads are local to each frame's local root
FRAME_BOX = {("S", 14): [17, 110.375, 420, 170], ("S", 15): [17, 290.375, 420, 170], ("S-FB", 5): [8, 60, 300, 80]}
QUADS = {("S", 9): [25, 118.375, 152, 118.375, 152, 139.875, 25, 139.875],   # in-process: already top coords
         ("S-FB", 3): [8, 8, 134, 8, 134, 29.5, 8, 29.5]}                    # OOPIF: local to the frame


class FakeChrome:
    def __init__(self, captcha=False, gone=()):
        self.captcha, self.gone, self.sent = captcha, set(gone), []
        self.texts = {}  # #167: frame id -> the visible text the page reader finds in that document
        self.shown = "10"  # #167 rf1: page.FRAMES_SEEN_JS: two rendered iframes, the first one same-origin
        self.frames = {"S": {None: MAIN, "FA": SAME}, "S-FB": {None: CROSS}, "S-FC": {None: CAPTCHA}}
        self.urls = {"T": MAIN_URL, "FA": SAME_URL, "FB": CROSS_URL, "FC": CAPTCHA_URL}

    async def attach(self, tid):
        if tid in self.gone:
            raise CDPError("Target.attachToTarget: No target with given id found")
        return "S-" + tid

    async def close(self):
        pass

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        params = params or {}
        self.sent.append((session_id, method, params))
        if method == "Target.getTargets":
            infos = [{"targetId": "T", "type": "page", "url": MAIN_URL},
                     {"targetId": "FB", "type": "iframe", "url": CROSS_URL, "parentFrameId": "T"}]
            if self.captcha:
                infos.append({"targetId": "FC", "type": "iframe", "url": CAPTCHA_URL, "parentFrameId": "FB"})
            return {"targetInfos": [t for t in infos if t["targetId"] not in self.gone]}
        if method == "Accessibility.getFullAXTree":
            return {"nodes": self.frames[session_id][params.get("frameId")]}
        if method == "DOM.describeNode":
            fid = {("S", 14): "FA", ("S", 15): "FB", ("S-FB", 5): "FC"}[(session_id, params["backendNodeId"])]
            return {"node": {"backendNodeId": params["backendNodeId"], "nodeName": "IFRAME", "frameId": fid}}
        if method == "Page.createIsolatedWorld":
            if params["frameId"] in self.gone:
                raise CDPError("Page.createIsolatedWorld: No frame for given id found")
            return {"executionContextId": "ctx-" + params["frameId"]}
        if method == "Runtime.evaluate":
            fid = params["contextId"][4:]
            expr = params["expression"]
            if expr == cli.DOC_JS:
                return {"result": {"value": [1.0, 200]}}
            if expr == page.FRAMES_SEEN_JS:
                return {"result": {"value": self.shown}}
            if expr.startswith("[document.title"):
                frames = [{"src": CAPTCHA_URL, "width": 300, "height": 80}] if self.captcha and fid == "FB" else []
                return {"result": {"value": ["Frame", frames]}}
            if "innerText" in expr:  # #167: the page reader; with `.includes("<text>")` only whether it is there
                m = re.search(r'\.includes\(("(?:[^"\\]|\\.)*")', expr)
                text = self.texts.get(fid, "")
                return {"result": {"value": json.loads(m.group(1)) in text if m else text}}
            if "scroll" in expr:
                return {"result": {"value": [0, 0]}}
            return {"result": {"value": [self.urls[fid], "Frames"]}}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"{session_id}|{params['executionContextId']}|{params['backendNodeId']}"}}
        if method == "Runtime.callFunctionOn":
            sid, _, bid = params["objectId"].split("|")
            fn = params["functionDeclaration"]
            if fn == page.FRAME_BOX_JS:
                return {"result": {"value": FRAME_BOX[(sid, int(bid))]}}
            if fn == page.SCROLLER_JS:
                return {"result": {"value": None}}
            if fn == getattr(page, "CHIP_CARET_JS", None):
                return {"result": {"value": None}}
            if fn == page.COVER_JS and params["arguments"][0]["objectId"].endswith("|99"):
                return {"result": {"value": "covered by div"}}
            return {"result": {"value": ""}}  # STYLE_JS / COVER_JS: visible, not covered
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1200, "clientHeight": 800, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            return {"quads": [QUADS[(session_id, params["backendNodeId"])]]}
        if method == "DOM.getNodeForLocation":
            x, y = params["x"], params["y"]
            if session_id == "S" and 17 <= x < 437 and 290 <= y < 461:
                return {"backendNodeId": 15, "frameId": "T"}  # the OOPIF's <iframe> element, as the parent sees it
            if session_id == "S" and 17 <= x < 437 and 110 <= y < 281:
                return {"backendNodeId": 10, "frameId": "FA"}  # in-process: the hit goes into the frame (text node)
            if session_id == "S-FB":
                return {"backendNodeId": 3, "frameId": "FB"}
            return {"backendNodeId": 5, "frameId": "T"}
        if method == "Input.dispatchMouseEvent":
            return {}
        raise AssertionError(f"unexpected {method} on {session_id}")


def run_with(tmp_path, argv, fake, state=None):
    run = cli.Run(cli.parser().parse_args(argv), {"ABX_HOME": str(tmp_path)})
    run.cdp, run.tab = fake, Tab(fake, "T", "S")
    run.state = state or {}
    return run


def snapshot(tmp_path, fake):
    run = run_with(tmp_path, ["snapshot"], fake)
    try:
        asyncio.run(run.cmd_snapshot())
        code = 0
    except cli.Fail as e:
        code = e.code
    return run, code, "\n".join(run.lines)


LINE = re.compile(r'^( *)- (\S+) "(.*)" \[((?:f\d+)?e\d+)\]')


def ref_of(out, role, name):
    hits = [m for m in map(LINE.match, out.split("\n")) if m and m.group(2) == role and m.group(3) == name]
    assert len(hits) == 1, (role, name, out)
    return hits[0]


# ---- refs ---------------------------------------------------------------------------------------------------------
def test_frame_refs_parse():
    assert cli.target_arg("e12") == cli.Ref(0, 12)
    assert cli.target_arg("f2e5") == cli.Ref(2, 5)
    assert cli.ref_arg("f1e3") == cli.Ref(1, 3)
    assert cli.target_arg("300,200") == (300.0, 200.0)
    for bad in ["f0e3", "fe3", "f2", "e", "f2e"]:
        with pytest.raises(Exception):
            cli.target_arg(bad)


def test_click_and_type_accept_frame_refs():
    assert cli.parser().parse_args(["click", "f2e5"]).target == cli.Ref(2, 5)
    assert cli.parser().parse_args(["type", "f1e3", "hi"]).ref == cli.Ref(1, 3)


# ---- snapshot -----------------------------------------------------------------------------------------------------
def test_snapshot_lists_in_process_and_out_of_process_frames(tmp_path):
    run, code, out = snapshot(tmp_path, FakeChrome())
    assert code == 0, out
    assert ref_of(out, "button", "Top button").group(4) == "e7"
    same, cross = ref_of(out, "button", "same frame button"), ref_of(out, "button", "cross frame button")
    assert same.group(4) == "f1e9" and ref_of(out, "textbox", "same frame field").group(4) == "f1e3"
    assert cross.group(4) == "f2e3" and ref_of(out, "textbox", "cross frame field").group(4) == "f2e7"
    # each frame's content sits one level under an iframe line that names the frame and its url
    for name, url, inner in [("Same-origin frame", SAME_URL, same), ("Cross-site frame", CROSS_URL, cross)]:
        head = [ln for ln in out.split("\n") if ln.lstrip().startswith(f'- iframe "{name}"')]
        assert len(head) == 1 and head[0].endswith(f"-> {url}"), out
        assert len(inner.group(1)) == len(head[0]) - len(head[0].lstrip()) + 2


def test_snapshot_records_frames_for_later_acts(tmp_path):
    run, code, _ = snapshot(tmp_path, FakeChrome())
    snap = run.state["snapshot"]
    assert snap["targetId"] == "T" and snap["doc"] == 1.0
    frames = snap["frames"]
    assert [(f["frame"], f["owner"], f["parent"], f["oopif"]) for f in frames] == [("FA", 14, 0, False),
                                                                                  ("FB", 15, 0, True)]
    json.dumps(snap)  # persisted in the agent state file


def test_out_of_process_frame_read_on_its_own_session(tmp_path):
    fake = FakeChrome()
    snapshot(tmp_path, fake)
    ax = [(s, p) for s, m, p in fake.sent if m == "Accessibility.getFullAXTree"]
    assert ("S", {"frameId": "FA"}) in ax and ("S-FB", {}) in ax
    assert not any(m.startswith("Target.setAutoAttach") for _, m, _ in fake.sent)


def test_captcha_frame_never_listed_and_hands_off(tmp_path):
    fake = FakeChrome(captcha=True)
    run, code, out = snapshot(tmp_path, fake)
    assert code == 3
    assert "not a robot" not in out
    assert not any(s == "S-FC" for s, _, _ in fake.sent), "never attach to or read a captcha frame"
    assert all(f["frame"] != "FC" for f in run.state["snapshot"]["frames"])


# ---- act ----------------------------------------------------------------------------------------------------------
STATE = {"targetId": "T", "snapshot": {"targetId": "T", "url": MAIN_URL, "doc": 1.0, "frames": [
    {"frame": "FA", "owner": 14, "parent": 0, "oopif": False},
    {"frame": "FB", "owner": 15, "parent": 0, "oopif": True, "doc": 1.0}]}}


def pressed(fake):
    return [(s, p) for s, m, p in fake.sent if m == "Input.dispatchMouseEvent" and p["type"] == "mousePressed"]


def test_click_in_out_of_process_frame_translates_to_top_coords(tmp_path):
    fake = FakeChrome()
    run = run_with(tmp_path, ["click", "f2e3"], fake, json.loads(json.dumps(STATE)))
    asyncio.run(run.click_ref(cli.Ref(2, 3)))
    (sid, p), = pressed(fake)
    assert sid == "S", "input goes to the top-level page; Chrome routes it into the frame"
    assert 17 + 8 <= p["x"] <= 17 + 134 and 290.375 + 8 <= p["y"] <= 290.375 + 29.5, p
    hits = [(s, q) for s, m, q in fake.sent if m == "DOM.getNodeForLocation"]
    assert ("S-FB", int(p["x"] - 17), int(p["y"] - 290.375)) in [(s, q["x"], q["y"]) for s, q in hits], hits
    assert ("S", int(p["x"]), int(p["y"])) in [(s, q["x"], q["y"]) for s, q in hits], \
        "the parent must hit-test its <iframe> at the click point (nothing covers the frame)"


def test_click_in_in_process_frame(tmp_path):
    fake = FakeChrome()
    run = run_with(tmp_path, ["click", "f1e9"], fake, json.loads(json.dumps(STATE)))
    asyncio.run(run.click_ref(cli.Ref(1, 9)))
    (sid, p), = pressed(fake)
    assert sid == "S" and 25 <= p["x"] <= 152 and 118.375 <= p["y"] <= 139.875, p
    worlds = {q["frameId"] for s, m, q in fake.sent if m == "Page.createIsolatedWorld"}
    assert "FA" in worlds, "frame nodes are resolved in that frame's own abx world"


def test_covered_frame_is_refused(tmp_path):
    fake = FakeChrome()
    orig = fake.send

    async def send(method, params=None, *, session_id=None, timeout=None):
        if method == "DOM.getNodeForLocation" and session_id == "S":
            fake.sent.append((session_id, method, params))
            return {"backendNodeId": 99, "frameId": "T"}  # an overlay in the main page over the iframe
        return await orig(method, params, session_id=session_id, timeout=timeout)
    fake.send = send
    run = run_with(tmp_path, ["click", "f2e3"], fake, json.loads(json.dumps(STATE)))
    with pytest.raises(cli.Fail, match="not clickable"):
        asyncio.run(run.click_ref(cli.Ref(2, 3)))
    assert not pressed(fake)


@pytest.mark.parametrize("ref, gone", [((2, 3), {"FB"}), ((1, 9), {"FA"}), ((3, 1), set())])
def test_ref_into_missing_frame_is_stale(tmp_path, ref, gone):
    fake, ref = FakeChrome(gone=gone), cli.Ref(*ref)
    run = run_with(tmp_path, ["click", "f1e1"], fake, json.loads(json.dumps(STATE)))
    with pytest.raises(cli.Fail, match="stale ref, run snapshot"):
        asyncio.run(run.click_ref(ref))
    assert not pressed(fake)


def test_action_log_row_names_the_ref(tmp_path):
    """Integration run 1 (r1-coder/integration-run1-ref-not-json.txt): every act on a ref exited 1 after printing ok,
    because the action log could not serialize the ref."""
    run = cli.Run(cli.parser().parse_args(["click", "f2e5"]), {"ABX_HOME": str(tmp_path)})
    cli.log_row(run, "ok", 0.0)
    (row,) = [json.loads(ln) for ln in next(tmp_path.glob("runs/*/actions.jsonl")).read_text().splitlines()]
    assert row["args"]["target"] == "f2e5"
    run = cli.Run(cli.parser().parse_args(["type", "e12", "secret"]), {"ABX_HOME": str(tmp_path)})
    cli.log_row(run, "ok", 0.0)
    assert '"ref": "e12"' in next(tmp_path.glob("runs/*/actions.jsonl")).read_text()


@pytest.mark.parametrize("ref", [(2, 3), (1, 9)])
def test_click_in_transformed_frame_is_refused(tmp_path, ref):
    """r1-verifier V1 (evidence/issues/9-iframes/r1-verifier/repro-branch/results.json): in an out-of-process frame
    under transform:scale(.5) the click landed on another element and abx said ok. FRAME_BOX_JS returns null for a
    scaled/rotated/skewed/zoomed <iframe>; the click must then be refused, never sent."""
    fake = FakeChrome()
    orig = fake.send

    async def send(method, params=None, *, session_id=None, timeout=None):
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.FRAME_BOX_JS:
            fake.sent.append((session_id, method, params))
            return {"result": {"value": None}}
        return await orig(method, params, session_id=session_id, timeout=timeout)
    fake.send = send
    run = run_with(tmp_path, ["click", "f1e1"], fake, json.loads(json.dumps(STATE)))
    with pytest.raises(cli.Fail, match=re.escape("not clickable (transformed iframe)")):
        asyncio.run(run.click_ref(cli.Ref(*ref)))
    assert not pressed(fake)


# ---- every ref command goes to the ref's frame (L3-V1: rebase onto hover #7, select #6, type text=False #66) ----------
CROSS_BUTTON = (17 + 8, 290.375 + 8, 17 + 134, 290.375 + 29.5)  # the OOPIF button's rect in page viewport coordinates


def frame_cmd(monkeypatch, tmp_path, argv, fake):
    async def act(self, kind, fn, domain=None):
        await fn()

    async def settle(self, *a, **k):
        pass

    monkeypatch.setattr(cli.Run, "act", act)
    monkeypatch.setattr(cli.Run, "settle", settle)
    run = run_with(tmp_path, argv, fake, json.loads(json.dumps(STATE)))
    asyncio.run(getattr(run, "cmd_" + argv[0])())
    return run


def calls(fake, fn):
    return [s for s, m, p in fake.sent if m == "Runtime.callFunctionOn" and p["functionDeclaration"] == fn]


def test_hover_on_frame_ref_moves_into_the_frame_without_pressing(monkeypatch, tmp_path):
    fake = FakeChrome()
    run = frame_cmd(monkeypatch, tmp_path, ["hover", "f2e3"], fake)
    moves = [p for s, m, p in fake.sent if m == "Input.dispatchMouseEvent"]
    assert moves and all(p["type"] == "mouseMoved" for p in moves) and not pressed(fake)
    x0, y0, x1, y1 = CROSS_BUTTON
    assert x0 <= moves[-1]["x"] <= x1 and y0 <= moves[-1]["y"] <= y1, moves[-1]
    assert {s for s, m, _ in fake.sent if m == "Input.dispatchMouseEvent"} == {"S"}
    assert "S-FB" in calls(fake, page.STYLE_JS), "the hover's checks run on the frame's node, not the page's node 3"
    assert run.tab.mouse == (moves[-1]["x"], moves[-1]["y"])


def test_hover_on_ref_into_missing_frame_is_stale(monkeypatch, tmp_path):
    with pytest.raises(cli.Fail, match="stale ref, run snapshot"):
        frame_cmd(monkeypatch, tmp_path, ["hover", "f3e1"], FakeChrome())


def test_type_on_frame_ref_clicks_in_the_frame_then_keys_go_to_the_page(monkeypatch, tmp_path):
    fake = FakeChrome()
    orig = fake.send

    async def send(method, params=None, *, session_id=None, timeout=None):
        if method == "Input.dispatchKeyEvent":
            fake.sent.append((session_id, method, params))
            return {}
        return await orig(method, params, session_id=session_id, timeout=timeout)
    fake.send = send
    monkeypatch.setitem(QUADS, ("S-FB", 7), [8, 40, 300, 40, 300, 60, 8, 60])  # the cross frame field
    frame_cmd(monkeypatch, tmp_path, ["type", "f2e7", "hi"], fake)
    (sid, p), = pressed(fake)
    assert sid == "S" and 17 + 8 <= p["x"] <= 17 + 300 and 290.375 + 40 <= p["y"] <= 290.375 + 60, p
    styles = [p["arguments"] for s, m, p in fake.sent if m == "Runtime.callFunctionOn"
              and p["functionDeclaration"] == page.STYLE_JS and s == "S-FB"]
    assert styles and styles[0] == [{"value": False}], "type refuses text nodes (#66) inside frames too"
    keys = [(s, p.get("text")) for s, m, p in fake.sent if m == "Input.dispatchKeyEvent" and p.get("text")]
    assert keys == [("S", "h"), ("S", "i")]


@pytest.mark.parametrize("ref, sid, ax", [("f2e3", "S-FB", {}), ("f1e9", "S", {"frameId": "FA"})])
def test_select_on_frame_ref_reads_the_select_in_its_frame(monkeypatch, tmp_path, ref, sid, ax):
    fake, sel = FakeChrome(), {"i": 0}
    orig = fake.send

    async def send(method, params=None, *, session_id=None, timeout=None):
        fn = (params or {}).get("functionDeclaration")
        if fn in (page.SELECT_JS, page.SELECTED_JS):
            fake.sent.append((session_id, method, params))
            assert session_id == sid, f"select read on {session_id}, not the frame's session {sid}"
            v = {"options": [["Choose", False], ["France", False]], "selected": sel["i"]} if fn == page.SELECT_JS \
                else sel["i"]
            return {"result": {"value": v}}
        if method == "Input.dispatchKeyEvent":
            fake.sent.append((session_id, method, params))
            if params.get("text") == "F":
                sel["i"] = 1
            return {}
        return await orig(method, params, session_id=session_id, timeout=timeout)
    fake.send = send
    run = frame_cmd(monkeypatch, tmp_path, ["select", ref, "France"], fake)
    assert 'selected: "France"' in run.lines
    assert {s for s, _ in pressed(fake)} == {"S"}
    assert {s for s, m, _ in fake.sent if m == "Input.dispatchKeyEvent"} == {"S"}
    assert (sid, ax) in [(s, p) for s, m, p in fake.sent if m == "Accessibility.getFullAXTree"], \
        "the menu-open check reads the frame's own AX tree"


def test_find_keeps_the_iframe_line_above_a_frame_match(tmp_path):
    run = run_with(tmp_path, ["snapshot", "--find", "cross frame button"], FakeChrome())
    asyncio.run(run.cmd_snapshot())
    out = "\n".join(run.lines).split("\n")
    assert [ln.strip() for ln in out[1:]] == [f'- iframe "Cross-site frame" -> {CROSS_URL}',
                                              '- button "cross frame button" [f2e3]'], out


def test_only_the_pages_modals_move_first(tmp_path):
    """A frame's node ids are its own: a modal inside a frame keeps its place under the iframe line."""
    modal = {"name": "modal", "value": {"type": "boolean", "value": True}}
    sub = [n(1, "RootWebArea", "Frame", 2, [2], CROSS_URL), {**n(2, "dialog", "Frame dialog", 7, [3]),
                                                              "properties": [modal]}, n(3, "button", "Close", 8)]
    out = page.format_snapshot(MAIN, MAIN_URL, "Frames", frames={(0, 15): (1, sub)}, on_screen={7}).split("\n")
    assert page.BEHIND_NOTE not in out
    assert out.index('  - dialog "Frame dialog" [f1e7]') == out.index(f'- iframe "Cross-site frame" -> {CROSS_URL}') + 1


def test_page_ref_is_still_a_plain_node_id():
    ref = cli.ref_arg("e12")
    assert ref == 12 and 12 == ref and ref != cli.Ref(1, 12) and cli.Ref(1, 12) != 12
    assert str(ref) == "e12" and str(cli.Ref(1, 12)) == "f1e12" and json.dumps(cli.Ref(1, 12).node) == "12"


# ---- text and wait --text see the frames snapshot lists (#167) -------------------------------------------------------
TEXTS = {"T": "Frames\nTop button", "FA": "same frame text", "FB": "cross frame text"}
TEXT_OUT = ["Frames", "Top button", f'- iframe "Same-origin frame" -> {SAME_URL}', "same frame text",
            f'- iframe "Cross-site frame" -> {CROSS_URL}', "cross frame text"]


def observe(tmp_path, argv, fake):
    """Run an observe command as `abx` would: (exit code, output lines)."""
    run = run_with(tmp_path, argv, fake)
    try:
        asyncio.run(getattr(run, "cmd_" + argv[0])())
        code = 0
    except cli.Fail as e:
        code, run.lines = e.code, [f"error: {e}"] + run.lines
    return code, "\n".join(run.lines).split("\n")


def listings(fake):
    """The page's own AX reads: each is one listing of its frames (a frame's read names the frame or its session)."""
    return [p for s, m, p in fake.sent if m == "Accessibility.getFullAXTree" and s == "S" and not p]


def test_text_prints_each_frames_text_under_its_iframe_line(tmp_path):
    fake = FakeChrome()
    fake.texts = dict(TEXTS)
    assert observe(tmp_path, ["text"], fake) == (0, TEXT_OUT)


def test_text_gives_no_line_to_a_frame_with_no_text(tmp_path):
    fake = FakeChrome()
    fake.texts = {"T": "Frames", "FB": "cross frame text"}
    assert observe(tmp_path, ["text"], fake) == (0, ["Frames", f'- iframe "Cross-site frame" -> {CROSS_URL}',
                                                     "cross frame text"])


def test_text_max_caps_the_frames_text_too(tmp_path):
    fake = FakeChrome()
    fake.texts = dict(TEXTS)
    full = "\n".join(TEXT_OUT)
    assert observe(tmp_path, ["text", "--max", "40"], fake) == (
        0, (full[:40] + f"\n… truncated ({len(full) - 40} more chars; use --max)").split("\n"))


def test_text_never_reads_a_captcha_frame(tmp_path):
    fake = FakeChrome(captcha=True)
    fake.texts = dict(TEXTS, FC="I'm not a robot")
    code, out = observe(tmp_path, ["text"], fake)
    assert code == 0 and out == TEXT_OUT
    assert not any(s == "S-FC" for s, _, _ in fake.sent), "never attach to or read a captcha frame"


@pytest.mark.parametrize("needle", ["same frame text", "cross frame text"])
def test_wait_finds_text_only_in_a_frame(tmp_path, needle):
    fake = FakeChrome()
    fake.texts = dict(TEXTS)
    assert observe(tmp_path, ["wait", "--text", needle, "--timeout", "3"], fake) == (
        0, [f"url={MAIN_URL} title=Frames"])


def test_wait_finds_a_frame_the_page_adds_late(tmp_path):
    """A booking widget's iframe often comes after the page has loaded: the frames are listed again while waiting."""
    fake = FakeChrome()
    fake.texts = dict(TEXTS)
    with_frames = fake.frames["S"][None]
    fake.frames["S"][None] = [n(1, "RootWebArea", "Frames", 2, [2], MAIN_URL), n(2, "button", "Top button", 7)]
    orig = fake.send

    async def send(method, params=None, *, session_id=None, timeout=None):
        r = await orig(method, params, session_id=session_id, timeout=timeout)
        if method == "Accessibility.getFullAXTree" and session_id == "S" and not params:
            fake.frames["S"][None] = with_frames  # the iframes are in the page from the next listing on
        return r
    fake.send = send
    t0 = time.monotonic()
    assert observe(tmp_path, ["wait", "--text", "cross frame text", "--timeout", "5"], fake) == (
        0, [f"url={MAIN_URL} title=Frames"])
    assert time.monotonic() - t0 < 2.5 and len(listings(fake)) == 2


def test_wait_lists_no_frames_when_the_page_has_the_text(tmp_path):
    fake = FakeChrome()
    fake.texts = dict(TEXTS)
    assert observe(tmp_path, ["wait", "--text", "Top button"], fake) == (0, [f"url={MAIN_URL} title=Frames"])
    assert not [m for _, m, _ in fake.sent if m in ("Accessibility.getFullAXTree", "DOM.describeNode",
                                                    "Target.getTargets")]


def test_wait_lists_frames_about_once_a_second_then_times_out(tmp_path):
    fake = FakeChrome()
    fake.texts = dict(TEXTS)
    assert observe(tmp_path, ["wait", "--text", "nowhere", "--timeout", "2.5"], fake) == (
        1, ["error: timeout: text 'nowhere' not on the page after 2.5 s"])
    assert 2 <= len(listings(fake)) <= 4


# ---- listing frames costs nothing on a page with none, and little on a big one (#167 rf1: r1-verifier V1, V2) --------
FRAMELESS = [n(1, "RootWebArea", "Frames", 2, [2], MAIN_URL), n(2, "button", "Top button", 7)]


def frameless():
    """A page with no frame, as page script and the AX tree both see it."""
    fake = FakeChrome()
    fake.texts, fake.shown, fake.frames["S"][None] = {"T": "Frames\nTop button"}, "", FRAMELESS
    return fake


def slow_listing(fake, secs):
    """Each of the page's own AX reads takes `secs`, as on a big page (~1 s at 16 000 elements, r1-verifier lag/)."""
    send = fake.send

    async def slow(method, params=None, *, session_id=None, timeout=None):
        if method == "Accessibility.getFullAXTree" and session_id == "S" and not params:
            await asyncio.sleep(secs)
        return await send(method, params, session_id=session_id, timeout=timeout)
    fake.send = slow
    return fake


def ax_reads(fake):
    return [p for _, m, p in fake.sent if m == "Accessibility.getFullAXTree"]


def test_text_reads_no_ax_tree_on_a_page_with_no_frame(tmp_path):
    fake = frameless()
    assert observe(tmp_path, ["text"], fake) == (0, ["Frames", "Top button"])
    assert ax_reads(fake) == []


def test_wait_reads_no_ax_tree_on_a_page_with_no_frame(tmp_path):
    fake = frameless()
    assert observe(tmp_path, ["wait", "--text", "nowhere", "--timeout", "2.5"], fake) == (
        1, ["error: timeout: text 'nowhere' not on the page after 2.5 s"])
    assert ax_reads(fake) == []


def test_wait_spends_at_most_about_a_tenth_of_its_time_on_slow_listings(tmp_path):
    """A 0.3 s listing is repeated after 2.7 s, not every second (which would list 4 times in 4 s)."""
    fake = slow_listing(FakeChrome(), 0.3)
    fake.texts = dict(TEXTS)
    assert observe(tmp_path, ["wait", "--text", "nowhere", "--timeout", "4"], fake)[0] == 1
    assert 1 <= len(listings(fake)) <= 2


def test_wait_lists_frames_again_as_soon_as_the_page_shows_a_new_one(tmp_path):
    """On a big page a widget's iframe that comes late is found at once: listed at 0 s, the next periodic listing of
    a 0.4 s listing is due at 4 s, the widget comes at 2 s."""
    fake = slow_listing(FakeChrome(), 0.4)
    fake.texts = dict(TEXTS)
    fake.shown, fake.frames["S"][None] = "1", [n(1, "RootWebArea", "Frames", 2, [2, 3], MAIN_URL), MAIN[1], MAIN[2]]
    send, t0 = fake.send, time.monotonic()

    async def widget_at_2_s(method, params=None, *, session_id=None, timeout=None):
        if time.monotonic() - t0 > 2:
            fake.shown, fake.frames["S"][None] = "10", MAIN
        return await send(method, params, session_id=session_id, timeout=timeout)
    fake.send = widget_at_2_s
    assert observe(tmp_path, ["wait", "--text", "cross frame text", "--timeout", "6"], fake) == (
        0, [f"url={MAIN_URL} title=Frames"])
    assert time.monotonic() - t0 < 3.5 and len(listings(fake)) == 2


def test_wait_attaches_to_a_frame_and_makes_its_world_once_however_often_it_lists(tmp_path):
    fake = FakeChrome()
    fake.texts, attached, attach = dict(TEXTS), [], fake.attach

    async def counted(tid):
        attached.append(tid)
        return await attach(tid)
    fake.attach = counted
    assert observe(tmp_path, ["wait", "--text", "nowhere", "--timeout", "2.5"], fake)[0] == 1
    worlds = sorted({(s, p["frameId"]) for s, m, p in fake.sent if m == "Page.createIsolatedWorld"})
    assert len(listings(fake)) >= 2 and attached == ["FB"] and worlds == [("S", "FA"), ("S", "T"), ("S-FB", "FB")]


# ---- an <iframe role="presentation"> is listed like any iframe (#278) ------------------------------------------------
def test_presentational_iframe_is_listed_read_and_waited_on(tmp_path):
    """Chrome gives <iframe role="presentation"> and role="none" the AX role IframePresentational, with no name
    (evidence/issues/278-presentational-iframe/r1-coder/ax-roles.txt): snapshot, text and wait --text see inside it."""
    fake = FakeChrome()
    fake.texts, fake.frames["S"][None] = dict(TEXTS), [*MAIN[:2], n(3, "IframePresentational", "", 14), MAIN[3]]
    line = f'- iframe "" -> {SAME_URL}'
    out = snapshot(tmp_path, fake)[2]
    assert ref_of(out, "button", "same frame button").group(4) == "f1e9" and line in out.split("\n"), out
    assert observe(tmp_path, ["text"], fake) == (0, [*TEXT_OUT[:2], line, *TEXT_OUT[3:]])
    assert observe(tmp_path, ["wait", "--text", "same frame text", "--timeout", "2"], fake) == (
        0, [f"url={MAIN_URL} title=Frames"])


# ---- a frame is listed whatever AX role its owner element has (#301) -------------------------------------------------
HELD = {14: "FA", 15: "FB"}  # owner element (backend id in the page) -> the frame it holds; 16 holds none (an image)


class OwnersChrome(FakeChrome):
    """Chrome gives an <iframe> with an ARIA role that role in the AX tree, and an <object>/<embed> PluginObject or
    EmbeddedObject (evidence/issues/278-presentational-iframe/r1-coder/ax-roles.txt, ax-raw.txt). Page script finds the
    owner elements themselves (page.OWNERS_JS): `owners` maps a document's frame id to their backend ids in document
    order. An owner left out is one page script cannot reach, as inside a closed shadow root. The page also holds an
    <object> showing an image (16): an owner element with no frame."""

    def __init__(self, owners, roles=("Iframe", "Iframe")):
        super().__init__()
        self.owners, self.texts = owners, dict(TEXTS)
        self.frames["S"][None] = [n(1, "RootWebArea", "Frames", 2, [2, 3, 4, 5], MAIN_URL), MAIN[1],
                                  n(3, roles[0], "Booking", 14), n(4, roles[1], "Checkout", 15),
                                  n(5, "PluginObject", "Logo", 16)]

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        params, js = params or {}, getattr(page, "OWNERS_JS", None)
        if method == "Runtime.evaluate" and js and (nth := re.fullmatch(re.escape(js) + r"\[(\d+)\]",
                                                                        params["expression"])):
            self.sent.append((session_id, method, params))
            found, i = self.owners.get(params["contextId"][4:], []), int(nth.group(1))
            return {"result": {"type": "object", "subtype": "node", "objectId": f"{session_id}|owner|{found[i]}"}
                    if i < len(found) else {"type": "undefined"}}
        if method == "DOM.describeNode" and "objectId" in params:
            self.sent.append((session_id, method, params))
            bid = int(params["objectId"].split("|")[2])
            node = {"backendNodeId": bid, "nodeName": "IFRAME" if bid in HELD else "OBJECT"}
            return {"node": {**node, "frameId": HELD[bid]} if bid in HELD else node}
        return await super().send(method, params, session_id=session_id, timeout=timeout)


OWNER_ROLES = ["region", "application", "button", "PluginObject", "EmbeddedObject"]
ROLE_TEXT_OUT = ["Frames", "Top button", f'- iframe "Booking" -> {SAME_URL}', "same frame text",
                 f'- iframe "Checkout" -> {CROSS_URL}', "cross frame text"]


@pytest.mark.parametrize("role", OWNER_ROLES)
def test_snapshot_lists_a_frame_whatever_role_its_owner_has(tmp_path, role):
    run, code, out = snapshot(tmp_path, OwnersChrome({"T": [16, 14, 15]}, roles=(role, "application")))
    assert code == 0, out
    lines = out.split("\n")
    assert f'- iframe "Booking" -> {SAME_URL}' in lines and f'- iframe "Checkout" -> {CROSS_URL}' in lines, out
    assert ref_of(out, "button", "same frame button").group(4) == "f1e9"
    assert ref_of(out, "button", "cross frame button").group(4) == "f2e3"
    assert '"Booking" [e14]' not in out and '"Checkout" [e15]' not in out, "an owner is an iframe line, not a control"
    assert [(f["frame"], f["owner"], f["parent"], f["oopif"]) for f in run.state["snapshot"]["frames"]] == [
        ("FA", 14, 0, False), ("FB", 15, 0, True)]


@pytest.mark.parametrize("role", OWNER_ROLES)
def test_text_and_wait_read_a_frame_whatever_role_its_owner_has(tmp_path, role):
    fake = OwnersChrome({"T": [16, 14, 15]}, roles=(role, "application"))
    assert observe(tmp_path, ["text"], fake) == (0, ROLE_TEXT_OUT)
    for needle in ("same frame text", "cross frame text"):
        assert observe(tmp_path, ["wait", "--text", needle, "--timeout", "2"], fake) == (
            0, [f"url={MAIN_URL} title=Frames"])


@pytest.mark.parametrize("role", OWNER_ROLES)
def test_click_reaches_a_frame_whatever_role_its_owner_has(tmp_path, role):
    fake = OwnersChrome({"T": [16, 14, 15]}, roles=(role, "application"))
    state = snapshot(tmp_path, fake)[0].state
    for ref in (cli.Ref(1, 9), cli.Ref(2, 3)):
        asyncio.run(run_with(tmp_path, ["click", str(ref)], fake, json.loads(json.dumps(state))).click_ref(ref))
    (s1, p1), (s2, p2) = pressed(fake)
    assert s1 == s2 == "S"
    assert 25 <= p1["x"] <= 152 and 118.375 <= p1["y"] <= 139.875, p1
    x0, y0, x1, y1 = CROSS_BUTTON
    assert x0 <= p2["x"] <= x1 and y0 <= p2["y"] <= y1, p2


def test_an_iframe_page_script_cannot_reach_is_still_listed(tmp_path):
    """An <iframe> inside a closed shadow root: page script finds no owner, and AX still calls it an Iframe."""
    fake = OwnersChrome({})
    out = snapshot(tmp_path, fake)[2]
    assert ref_of(out, "button", "same frame button").group(4) == "f1e9"
    assert ref_of(out, "button", "cross frame button").group(4) == "f2e3"
    assert observe(tmp_path, ["text"], fake) == (0, ROLE_TEXT_OUT)


# ---- text and wait read no AX tree when a page's <object> or <embed> shows an image, an SVG one too (#301 rf1, V1) ---
# The abx world's view of each element, as Chrome 159 gives it: an <iframe> or an <object> that holds a frame has a
# contentWindow, an <object> that shows an image has null, and an <embed> has no contentWindow property
# (evidence/issues/301-frame-owner-roles/r1-verifier/contentwindow.txt). window.length counts the frames held by
# elements outside shadow roots, hidden ones too (rf1-coder/seen-after.txt). An SVG is a frame: getSVGDocument() returns
# its document when page script may read it (same origin), else null, and `type` is what the page wrote
# (rf1-coder/svg-probe.txt).
IMAGE_OBJECT = {"localName": "object", "type": "", "contentWindow": None, "contentDocument": None}
EMBED = {"localName": "embed", "type": ""}
FRAME_OBJECT = {"localName": "object", "type": "text/html", "contentWindow": {}, "contentDocument": {}}
HIDDEN_IFRAME = {"localName": "iframe", "contentWindow": {}, "contentDocument": {}, "shown": False}
SVG_OBJECT = {"localName": "object", "type": "", "contentWindow": {}, "contentDocument": {}, "svg": True}
CROSS_SVG_OBJECT = {"localName": "object", "type": "image/svg+xml", "contentWindow": {}, "contentDocument": None}
CROSS_SVG_EMBED = {"localName": "embed", "type": "image/svg+xml"}


class SeenChrome(OwnersChrome):
    """OwnersChrome whose page runs page.FRAMES_SEEN_JS in node, on a document holding `elements` (none in a shadow
    root) with `child_frames` as window.length."""

    def __init__(self, owners, elements, child_frames, **kw):
        super().__init__(owners, **kw)
        self.dom = (f"const els = {json.dumps(elements)}"
                    ".map(e => ({...e, checkVisibility: () => e.shown !== false, "
                    "getSVGDocument: () => e.svg ? {} : null}));\n"
                    "const document = {querySelectorAll: s => els.filter(e => s === '*' || "
                    "s.split(',').some(t => t.trim().split(':')[0] === e.localName))};\n"
                    f"const window = {{length: {child_frames}}};\n")

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        if method == "Runtime.evaluate" and params["expression"] == page.FRAMES_SEEN_JS:
            self.sent.append((session_id, method, params))
            js = f"{self.dom}process.stdout.write(JSON.stringify({params['expression']}));"
            out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
            return {"result": {"value": json.loads(out)}}
        return await super().send(method, params, session_id=session_id, timeout=timeout)


@pytest.mark.parametrize("elements, child_frames", [([IMAGE_OBJECT], 0), ([EMBED], 0),
                                                    ([IMAGE_OBJECT, EMBED], 0), ([HIDDEN_IFRAME, EMBED], 1),
                                                    ([SVG_OBJECT], 1), ([CROSS_SVG_OBJECT], 1), ([CROSS_SVG_EMBED], 1)],
                         ids=["object", "embed", "object and embed", "embed and a hidden iframe", "svg object",
                              "cross-site svg object", "cross-site svg embed"])
def test_text_and_wait_read_no_ax_tree_when_the_pages_objects_show_images(tmp_path, elements, child_frames):
    fake = SeenChrome({}, elements, child_frames)
    fake.texts, fake.frames["S"][None] = {"T": "Frames\nTop button"}, FRAMELESS
    assert observe(tmp_path, ["text"], fake) == (0, ["Frames", "Top button"])
    assert observe(tmp_path, ["wait", "--text", "nowhere", "--timeout", "1"], fake) == (
        1, ["error: timeout: text 'nowhere' not on the page after 1 s"])
    assert ax_reads(fake) == []


@pytest.mark.parametrize("owners, elements, child_frames, out", [
    ([16, 14, 15], [IMAGE_OBJECT, FRAME_OBJECT, EMBED], 2, ROLE_TEXT_OUT),
    ([15], [EMBED], 1, ROLE_TEXT_OUT[:2] + ROLE_TEXT_OUT[4:])], ids=["object and embed beside an image", "embed alone"])
def test_text_and_wait_read_the_frames_objects_and_embeds_hold(tmp_path, owners, elements, child_frames, out):
    fake = SeenChrome({"T": owners}, elements, child_frames, roles=("PluginObject", "EmbeddedObject"))
    assert observe(tmp_path, ["text"], fake) == (0, out)
    assert observe(tmp_path, ["wait", "--text", "cross frame text", "--timeout", "2"], fake) == (
        0, [f"url={MAIN_URL} title=Frames"])


# ---- only the page's own calls can be held for a pending navigation (#235) --------------------------------------------
class HeldFrame(FakeChrome):
    """The page "T" on session "S", whose renderer still draws, so Chrome sends its screenshot; a script keeps the
    out-of-process frame FB's renderer busy, so nothing on FB's session answers before the client's call timeout."""

    def __init__(self):
        super().__init__()
        self.handlers = {}

    async def attach(self, tid):
        return "S" if tid == "T" else await super().attach(tid)

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        if session_id == "S-FB":
            raise TimeoutError(f"{method}: no answer")
        if method == "Page.captureScreenshot":
            return {"data": ""}
        return await super().send(method, params, session_id=session_id, timeout=timeout)


def test_a_frame_that_stops_answering_while_the_page_draws_is_handed_off_not_called_loading(monkeypatch, tmp_path):
    """#235 R2-235-1: the page's screenshot says nothing about an out-of-process frame's renderer, so a frame that
    stops answering is a hung frame: the exit-3 hand-off, never `the page is still loading`, which an agent waits out."""
    fake = HeldFrame()

    async def connect(url, **kw):
        return fake
    monkeypatch.setattr(cli.chrome, "ensure", lambda port, profile: "ws://fake")
    monkeypatch.setattr(cli.chrome, "user_data_dir", lambda port: None)
    monkeypatch.setattr(cli.CDP, "connect", connect)
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "it.json").write_text(json.dumps({"targetId": "T"}))
    run = cli.Run(cli.parser().parse_args(["text"]), {"ABX_HOME": str(tmp_path), "ABX_PORT": "9399", "ABX_AGENT": "it"})
    lines, code = asyncio.run(run.main())
    assert code == 3, lines
    assert lines[0].startswith("error: page not responding (JS dialog open, or page hung)")


# ---- wait --gone counts the listed frames as wait --text does (#348) -----------------------------------------------
def test_wait_gone_keeps_waiting_while_a_frame_still_shows_the_text(tmp_path):
    fake = FakeChrome()
    fake.texts = dict(TEXTS)
    assert observe(tmp_path, ["wait", "--gone", "cross frame text", "--timeout", "1.5"], fake) == (
        1, ['error: timeout: "cross frame text" still on the page after 1.5 s'])


def test_wait_gone_returns_once_neither_the_page_nor_a_frame_shows_the_text(tmp_path):
    fake = FakeChrome()
    fake.texts = dict(TEXTS)
    assert observe(tmp_path, ["wait", "--gone", "Searching…", "--timeout", "3"], fake) == (
        0, [f"url={MAIN_URL} title=Frames"])


def test_wait_gone_keeps_waiting_while_a_listed_frame_cannot_be_read(tmp_path):
    """A frame between two documents may show the text again once it answers, as an unreadable page may: neither ends
    a wait."""
    fake = FakeChrome(gone={"FA"})
    fake.texts = dict(TEXTS)
    assert observe(tmp_path, ["wait", "--gone", "Searching…", "--timeout", "1.5"], fake) == (
        1, ['error: timeout: "Searching…" still on the page after 1.5 s'])
