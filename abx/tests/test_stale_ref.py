"""#282: a ref names a node of the document the last snapshot read, not of its URL. Chrome numbers backend node ids
per renderer process, from 1 in a new one (evidence/issues/282-ref-document-binding/r1-coder/repro-main.txt), so
once the same URL loads in another process an old ref can name another node there; abx pressed it and said ok. The
fake Chrome below numbers each process's nodes the same way. Each command is a new Run on the state the last one
left, through JSON, as `abx` keeps it in the agent state file."""
import asyncio
import json

import pytest

from abx import cli, page
from abx.cdp import CDPError
from abx.page import Tab

LIST = "http://a.localhost:8771/rows.html"
TOP = "http://127.0.0.1:8771/booking.html"
STEP1 = "http://c.localhost:8771/step.html?n=1"
STEP2 = "http://d.localhost:8771/step.html?n=2"
ROWS = ["8:10 AM", "9:20 AM", "10:30 AM"]
FRAME_BOX = [10, 200, 400, 300]  # the <iframe>'s content box in the page's viewport, below the page's rows


def rows(times):
    return [("heading", "Your tee times")] + [c for t in times for c in (("link", f"{t} details"),
                                                                         ("button", f"Cancel {t}"))]


class Process:
    """A renderer process: it numbers the nodes of the documents it loads from 1 up."""

    def __init__(self):
        self.last = 0

    def number(self):
        self.last += 1
        return self.last


class Document:
    """A loaded document: its url (replaceState may change it) and a new performance.timeOrigin; under the root, its
    controls [(role, name)], each a backend id in `process`, one per 40 px row (local to the document's viewport)."""
    origin = 1765200000000.0

    def __init__(self, url, controls, process):
        Document.origin += 731.125
        self.url, self.time_origin, self.root = url, Document.origin, process.number()
        self.controls = [(role, name, process.number()) for role, name in controls]

    def box(self, backend_id):
        i = next(i for i, (_, _, b) in enumerate(self.controls) if b == backend_id)
        return [8, 8 + 40 * i, 200, 30]

    def at(self, x, y):
        for _, _, b in self.controls:
            bx, by, bw, bh = self.box(b)
            if bx <= x < bx + bw and by <= y < by + bh:
                return b
        return self.root

    def name(self, backend_id):
        return next((n for _, n, b in self.controls if b == backend_id), "(no control)")

    def ax(self):
        kids = [{"nodeId": str(b), "ignored": False, "role": {"value": r}, "name": {"value": n},
                 "backendDOMNodeId": b, "childIds": []} for r, n, b in self.controls]
        root = {"nodeId": "root", "ignored": False, "role": {"value": "RootWebArea"}, "name": {"value": "Page"},
                "backendDOMNodeId": self.root, "childIds": [k["nodeId"] for k in kids],
                "properties": [{"name": "url", "value": {"value": self.url}}]}
        return [root] + kids


class FakeChrome:
    """One tab (target T, session S); its page may hold one cross-site iframe (frame F: its own target and session S-F,
    its <iframe> the page's "Iframe" control). `pressed` names what each mousePressed landed on; `inputs` counts every
    input event. `swap`, if set, runs once right after the next AX read of that session (a load that commits then)."""

    def __init__(self):
        self.page = self.frame = None
        self.pressed, self.inputs, self.swap = [], 0, {}
        self.unreadable = False  # the page's identity cannot be read (its isolated-world eval fails)
        self.load_before_read = None  # #116: runs once just before the next text read (a load that commits then)
        self.detached = set()  # #116: nodes the page removed but still holds; they resolve until Chrome collects them

    def doc(self, session_id):
        return self.frame if session_id == "S-F" else self.page

    async def attach(self, tid):
        if tid == "F" and self.frame:
            return "S-F"
        raise CDPError("Target.attachToTarget: No target with given id found")

    async def close(self):
        pass

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        params, doc = params or {}, self.doc(session_id)
        if method == "Target.getTargets":
            frames = [{"targetId": "F", "type": "iframe", "url": self.frame.url}] if self.frame else []
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.page.url}] + frames}
        if method == "Accessibility.getFullAXTree":
            nodes = doc.ax()
            if then := self.swap.pop(session_id, None):
                then()
            return {"nodes": nodes}
        if method == "DOM.describeNode":
            return {"node": {"backendNodeId": params["backendNodeId"], "nodeName": "IFRAME", "frameId": "F"}}
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": f"{session_id}/{doc.time_origin}"}
        if method in ("Emulation.setFocusEmulationEnabled", "Page.enable"):
            return {}
        if method == "Runtime.evaluate":
            expr = params["expression"]
            if expr == cli.DOC_JS:
                if self.unreadable and session_id == "S":
                    raise CDPError("Runtime.evaluate: Cannot find context with specified id")
                return {"result": {"value": [doc.time_origin, 200]}}
            if expr == "[location.href, document.title]":
                return {"result": {"value": [doc.url, "Page"]}}
            if expr == page.FRAMES_SEEN_JS:
                return {"result": {"value": "0" if self.frame else ""}}
            if expr == "[scrollX, scrollY]":
                return {"result": {"value": [0, 0]}}
            return {"result": {"value": ["Page", []]}}  # the challenge check: [title, frames]
        if method == "DOM.resolveNode":
            if params["backendNodeId"] not in [doc.root] + [b for _, _, b in doc.controls]:
                raise CDPError("DOM.resolveNode: No node with given id found")
            return {"object": {"objectId": f"{session_id}|{params['backendNodeId']}"}}
        if method == "Runtime.callFunctionOn":
            fn = params["functionDeclaration"]
            if "innerText" in fn:  # #116: the text reader; a control's text is its name, read where it lands now
                if then := self.load_before_read:
                    self.load_before_read = None
                    then()
                if int(params["objectId"].split("|")[1]) in self.detached:
                    return {"result": {"value": None}}
                return {"result": {"value": self.doc(session_id).name(int(params["objectId"].split("|")[1]))}}
            if fn == page.FRAME_BOX_JS:
                return {"result": {"value": FRAME_BOX}}
            if fn == page.CHIP_CARET_JS:
                return {"result": {"value": None}}
            return {"result": {"value": None if fn in (page.SCROLLER_JS, page.STRIP_JS) else ""}}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1200, "clientHeight": 800, "pageX": 0, "pageY": 0}}
        if method == "DOM.getContentQuads":
            x, y, w, h = doc.box(params["backendNodeId"])
            return {"quads": [[x, y, x + w, y, x + w, y + h, x, y + h]]}
        if method == "DOM.getNodeForLocation":
            x, y = params["x"], params["y"]
            if session_id == "S" and self.frame and self.in_frame(x, y):
                return {"backendNodeId": self.owner(), "frameId": "T"}
            return {"backendNodeId": doc.at(x, y), "frameId": "F" if session_id == "S-F" else "T"}
        if method in ("Input.dispatchMouseEvent", "Input.dispatchKeyEvent"):
            self.inputs += 1
            if params.get("type") == "mousePressed":
                x, y = params["x"], params["y"]
                if self.frame and self.in_frame(x, y):
                    self.pressed.append(self.frame.name(self.frame.at(x - FRAME_BOX[0], y - FRAME_BOX[1])))
                else:
                    self.pressed.append(self.page.name(self.page.at(x, y)))
            return {}
        raise AssertionError(f"unexpected {method} on {session_id}")

    def in_frame(self, x, y):
        fx, fy, fw, fh = FRAME_BOX
        return fx <= x < fx + fw and fy <= y < fy + fh

    def owner(self):
        return next(b for r, _, b in self.page.controls if r == "Iframe")


def command(monkeypatch, tmp_path, fake, state, argv):
    """Run one abx command on `fake` from `state`: (its error or None, its output, the state it leaves). The act is
    just its function (pacing, focus and settle are tested elsewhere)."""
    async def act(self, kind, fn, domain=None):
        await fn()

    async def nothing(*a, **k):
        pass

    monkeypatch.setattr(cli.Run, "act", act)
    monkeypatch.setattr(cli.Run, "settle", nothing)
    monkeypatch.setattr(page.asyncio, "sleep", nothing)
    run = cli.Run(cli.parser().parse_args(argv), {"ABX_HOME": str(tmp_path)})
    run.cdp, run.tab, run.state = fake, Tab(fake, "T", "S", mouse=(600.0, 700.0)), json.loads(json.dumps(state))
    try:
        asyncio.run(getattr(run, "cmd_" + argv[0])())
    except cli.Fail as e:
        return e, "\n".join(run.lines), run.state
    return None, "\n".join(run.lines), run.state


def snapshot(monkeypatch, tmp_path, fake):
    """`abx snapshot`: (its outline, the state it leaves)."""
    err, out, state = command(monkeypatch, tmp_path, fake, {"targetId": "T"}, ["snapshot"])
    assert err is None, err
    return out, state


def ref_to(out, role, name):
    """The ref `snapshot` printed for the control `name`."""
    line = next(ln for ln in out.split("\n") if f'- {role} "{name}"' in ln)
    return line.split("[")[-1].split("]")[0]


ACTS = [["click", "{}"], ["hover", "{}"], ["type", "{}", "hi"]]  # a press, a pointer move alone, keys


def act_on(argv, ref):
    return [a.format(ref) for a in argv]


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_old_page_ref_is_refused_once_the_same_url_loads_in_a_new_process(monkeypatch, tmp_path, argv):
    """The issue's page case: the list, a link to another site, `open` of the list's own URL (in a new process, with
    one more row at the top), then the old ref of "Cancel 9:20 AM", which there names "Cancel 8:10 AM"."""
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Cancel 9:20 AM")
    fake.page = Document(LIST, rows(["7:00 AM"] + ROWS), Process())
    assert fake.page.name(int(old[1:])) == "Cancel 8:10 AM", "the fake renumbers as Chrome does"
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert (str(err), fake.inputs, fake.pressed) == ("stale ref, run snapshot", 0, [])


def booking(fake):
    """booking.html: the page (and a button of its own), and in its cross-site iframe step 1 of the widget."""
    fake.page = Document(TOP, [("heading", "Book a tee time"), ("button", "Top button"), ("Iframe", "Booking")],
                         Process())
    fake.frame = Document(STEP1, [("heading", "Step 1: your details"), ("link", "Continue to payment"),
                                  ("button", "Help")], Process())


def step2():
    return Document(STEP2, [("heading", "Step 2: payment"), ("button", "Pay $450 now"), ("button", "Cancel booking")],
                    Process())


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_old_frame_ref_is_refused_once_the_frame_loads_its_next_step_in_a_new_process(monkeypatch, tmp_path, argv):
    """The issue's iframe case: the widget's frame (same frame id, same page) goes to step 2 on another site; the old
    ref of step 1's "Help" names step 2's "Cancel booking" there."""
    fake = FakeChrome()
    booking(fake)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Help")
    assert old.startswith("f1e")
    fake.frame = step2()
    assert fake.frame.name(int(old[3:])) == "Cancel booking", "the fake renumbers as Chrome does"
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert (str(err), fake.inputs, fake.pressed) == ("stale ref, run snapshot", 0, [])


@pytest.mark.parametrize("where", ["page", "frame"])
def test_refs_of_a_document_replaced_while_snapshot_read_it_are_refused(monkeypatch, tmp_path, where):
    """A load that commits right after the snapshot read a document's AX tree: the refs it printed are that old
    document's, so they must be refused, never sent to the new one (where their numbers name other controls)."""
    fake = FakeChrome()
    if where == "page":
        fake.page = Document(LIST, rows(ROWS), Process())
        fake.swap["S"] = lambda: setattr(fake, "page", Document(LIST, rows(["7:00 AM"] + ROWS), Process()))
        name, prefix = "Cancel 9:20 AM", "e"
    else:
        booking(fake)
        fake.swap["S-F"] = lambda: setattr(fake, "frame", step2())
        name, prefix = "Help", "f1e"
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", name)
    assert old.startswith(prefix)
    err, _, _ = command(monkeypatch, tmp_path, fake, state, ["click", old])
    assert (str(err), fake.inputs, fake.pressed) == ("stale ref, run snapshot", 0, [])


def test_ref_still_clicks_after_a_click_that_only_replaced_the_url(monkeypatch, tmp_path):
    """history.replaceState changes the URL, not the document: its refs still name its nodes."""
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    fake.page.url = LIST + "?only=920"
    err, _, _ = command(monkeypatch, tmp_path, fake, state, ["click", ref_to(out, "button", "Cancel 9:20 AM")])
    assert err is None, err
    assert fake.pressed == ["Cancel 9:20 AM"]


def test_page_ref_still_clicks_when_only_a_frame_loaded_a_new_document(monkeypatch, tmp_path):
    """A frame that reloads (an ad, a widget's next step) does not stale the page's own refs."""
    fake = FakeChrome()
    booking(fake)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    fake.frame = step2()
    err, _, _ = command(monkeypatch, tmp_path, fake, state, ["click", ref_to(out, "button", "Top button")])
    assert err is None, err
    assert fake.pressed == ["Top button"]


def test_refs_are_refused_while_the_page_identity_cannot_be_read(monkeypatch, tmp_path):
    """A snapshot that could not read its document's identity binds its refs to nothing: they are refused, even when
    the act cannot read the identity either (two unknowns are not the same document)."""
    fake = FakeChrome()
    fake.page, fake.unreadable = Document(LIST, rows(ROWS), Process()), True
    out, state = snapshot(monkeypatch, tmp_path, fake)
    fake.page = Document(LIST, rows(["7:00 AM"] + ROWS), Process())
    err, _, _ = command(monkeypatch, tmp_path, fake, state, ["click", ref_to(out, "button", "Cancel 9:20 AM")])
    assert (str(err), fake.inputs, fake.pressed) == ("stale ref, run snapshot", 0, [])


ACT = cli.Run.act  # the whole act, which `command` stubs


def paced(monkeypatch, tmp_path, fake, state, argv, load=lambda: None):
    """Run one abx command on `fake` from `state` with its whole act, where `load` runs during the act's pacing wait
    (`pace.Pacer.before`, which can sleep for seconds): its error or None. Focus and settle are tested elsewhere."""
    def before(domain):
        load()
        return 0.0

    async def nothing(*a, **k):
        pass

    monkeypatch.setattr(cli.Run, "act", ACT)
    monkeypatch.setattr(cli.Run, "settle", nothing)
    monkeypatch.setattr(page.asyncio, "sleep", nothing)
    monkeypatch.setattr(cli.chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(cli.chrome, "restore_front", lambda front, port: None)
    run = cli.Run(cli.parser().parse_args(argv), {"ABX_HOME": str(tmp_path)})
    run.cdp, run.tab, run.state = fake, Tab(fake, "T", "S", mouse=(600.0, 700.0)), json.loads(json.dumps(state))
    run.pacer.before = before
    try:
        asyncio.run(getattr(run, "cmd_" + argv[0])())
    except cli.Fail as e:
        return e
    return None


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_page_ref_is_refused_when_the_same_url_loads_in_a_new_process_while_the_act_waits_its_turn(
        monkeypatch, tmp_path, argv):
    """#309: the pacing wait comes after the ref was checked and can last seconds. The list's own URL loads again in a
    new process during it (a meta refresh, a redirect back), where the old ref of "Cancel 9:20 AM" names
    "Cancel 8:10 AM"."""
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Cancel 9:20 AM")
    err = paced(monkeypatch, tmp_path, fake, state, act_on(argv, old),
                lambda: setattr(fake, "page", Document(LIST, rows(["7:00 AM"] + ROWS), Process())))
    assert (str(err), fake.inputs, fake.pressed) == ("stale ref, run snapshot", 0, [])


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_frame_ref_is_refused_when_the_frame_loads_its_next_step_while_the_act_waits_its_turn(
        monkeypatch, tmp_path, argv):
    """#309: the widget's frame goes to step 2 on another site during the pacing wait, where the old ref of step 1's
    "Help" names "Cancel booking". `type` attaches the frame before the wait, to ask whether the node takes text."""
    fake = FakeChrome()
    booking(fake)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Help")
    err = paced(monkeypatch, tmp_path, fake, state, act_on(argv, old), lambda: setattr(fake, "frame", step2()))
    assert (str(err), fake.inputs, fake.pressed) == ("stale ref, run snapshot", 0, [])


@pytest.mark.parametrize("argv", [["click", "{}"], ["type", "{}", "hi"]], ids=lambda a: a[0])
@pytest.mark.parametrize("name", ["Top button", "Help"])
def test_ref_acts_on_its_node_when_nothing_loads_while_the_act_waits_its_turn(monkeypatch, tmp_path, argv, name):
    """The whole act, its wait included, refuses no ref whose documents stayed: a page ref, and a frame ref."""
    fake = FakeChrome()
    booking(fake)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    err = paced(monkeypatch, tmp_path, fake, state, act_on(argv, ref_to(out, "button", name)))
    assert err is None, err
    assert fake.pressed == [name]


# ---- text <ref> (#116): the text of the one node a ref names, in the document the snapshot read -------------------
def text_of(monkeypatch, tmp_path, fake, state, argv):
    """`abx text <ref> ...`: (its error or None, its output)."""
    err, out, _ = command(monkeypatch, tmp_path, fake, state, ["text", *argv])
    return err and str(err), out


def replaceable(fake, where):
    """The list (`where` = "page") or the booking widget's frame: (the name of the control the test reads, a load after
    which that control's backend id names another control in a new document)."""
    if where == "page":
        fake.page = Document(LIST, rows(ROWS), Process())
        return "Cancel 9:20 AM", lambda: setattr(fake, "page", Document(LIST, rows(["7:00 AM"] + ROWS), Process()))
    booking(fake)
    return "Help", lambda: setattr(fake, "frame", step2())


@pytest.mark.parametrize("name", ["Top button", "Help"])
def test_text_of_a_ref_prints_that_node_s_text_alone(monkeypatch, tmp_path, name):
    """A page ref and a frame ref each print their own node's text, read in their own frame's document: the other
    document numbers its nodes from 1 too, and has another node under the same number."""
    fake = FakeChrome()
    booking(fake)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    ref = ref_to(out, "button", name)
    other = fake.page if ref.startswith("f") else fake.frame
    assert other.name(int(ref.split("e")[-1])) not in ("(no control)", name)
    assert text_of(monkeypatch, tmp_path, fake, state, [ref]) == (None, name)


def test_text_of_a_ref_is_cut_at_max(monkeypatch, tmp_path):
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    assert text_of(monkeypatch, tmp_path, fake, state, [ref_to(out, "button", "Cancel 9:20 AM"), "--max", "6"]) == (
        None, "Cancel\n… truncated (8 more chars; use --max)")


@pytest.mark.parametrize("where", ["page", "frame"])
def test_text_of_a_ref_from_a_document_since_replaced_is_refused(monkeypatch, tmp_path, where):
    """The list's own URL loads again in a new process, where the old ref of "Cancel 9:20 AM" names "Cancel 8:10 AM";
    the widget's frame goes to step 2, where the old ref of "Help" names "Cancel booking". No text is printed."""
    fake = FakeChrome()
    name, load = replaceable(fake, where)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    load()
    assert text_of(monkeypatch, tmp_path, fake, state, [ref_to(out, "button", name)]) == (
        "stale ref, run snapshot", "")


@pytest.mark.parametrize("where", ["page", "frame"])
def test_text_of_a_ref_is_refused_when_a_load_commits_just_before_the_read(monkeypatch, tmp_path, where):
    """The load comes once the command has begun, just before the node's text is read: the read lands in the new
    document, where the ref's number names another node, and that node's text is not printed."""
    fake = FakeChrome()
    name, fake.load_before_read = replaceable(fake, where)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    assert text_of(monkeypatch, tmp_path, fake, state, [ref_to(out, "button", name)]) == (
        "stale ref, run snapshot", "")


def test_text_of_a_ref_whose_node_the_page_removed_is_a_stale_ref(monkeypatch, tmp_path):
    """Same document, the row gone (a list that drops a cancelled tee time in place)."""
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    fake.page.controls = [c for c in fake.page.controls if c[1] != "Cancel 9:20 AM"]
    assert text_of(monkeypatch, tmp_path, fake, state, [ref_to(out, "button", "Cancel 9:20 AM")]) == (
        "stale ref, run snapshot", "")


def test_text_of_a_ref_whose_node_the_page_removed_but_still_holds_is_a_stale_ref(monkeypatch, tmp_path):
    """Chrome resolves a removed node's backend id until it collects the node, so a page that keeps the removed row in
    a variable leaves its ref resolvable; the read finds the node out of its document and prints no text."""
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    ref = ref_to(out, "button", "Cancel 9:20 AM")
    fake.detached.add(int(ref[1:]))
    assert text_of(monkeypatch, tmp_path, fake, state, [ref]) == ("stale ref, run snapshot", "")
