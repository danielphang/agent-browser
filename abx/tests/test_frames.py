"""#9: snapshot and act inside iframes, in-process (same-site) and out-of-process (cross-site).
A fake Chrome stands in for the browser; the real-Chrome proof is stealth-check/t_abx.py on frames.html.
Shapes (Iframe AX nodes, DOM.describeNode frameId, iframe targets, local OOPIF quads, hit tests) are from the spike,
evidence/issues/9-iframes/r1-coder/spike-1.txt and spike-2.txt."""
import asyncio
import json
import re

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
            if expr.startswith("[document.title"):
                frames = [{"src": CAPTCHA_URL, "width": 300, "height": 80}] if self.captcha and fid == "FB" else []
                return {"result": {"value": ["Frame", frames]}}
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
    assert snap["targetId"] == "T" and snap["url"] == MAIN_URL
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
STATE = {"targetId": "T", "snapshot": {"targetId": "T", "url": MAIN_URL, "frames": [
    {"frame": "FA", "owner": 14, "parent": 0, "oopif": False},
    {"frame": "FB", "owner": 15, "parent": 0, "oopif": True}]}}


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
