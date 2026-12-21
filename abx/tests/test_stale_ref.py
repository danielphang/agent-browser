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
    input event. `swap`, if set, runs once right after the next AX read of that session (a load that commits then).
    A node shows its control's name now and nothing else: `page.MISSING_WORDS_JS` finds missing any other name."""

    def __init__(self):
        self.page = self.frame = None
        self.pressed, self.inputs, self.swap = [], 0, {}
        self.unreadable = False  # the page's identity cannot be read (its isolated-world eval fails)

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
            if fn == getattr(page, "MISSING_WORDS_JS", None):
                shows = doc.name(int(params["objectId"].split("|")[1]))
                return {"result": {"value": "" if shows == params["arguments"][0]["value"] else shows}}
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


def redraw(doc, names):
    """The page rewrites its controls in place, as a results list that keeps its row nodes after a filter does (#355):
    each control keeps its node and shows the name `names` gives for its old one."""
    doc.controls = [(role, names.get(name, name), b) for role, name, b in doc.controls]


LATER = {"9:20 AM details": "10:30 AM details", "Cancel 9:20 AM": "Cancel 10:30 AM"}


def refused(err, fake):
    return str(err).startswith("stale ref, run snapshot"), fake.inputs, fake.pressed


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_old_ref_is_refused_once_the_page_rewrites_its_node_to_show_another_row(monkeypatch, tmp_path, argv):
    """#355: a filter redraws the list in place, in the same document: the page keeps its row nodes and rewrites their
    text, so the old ref of "Cancel 9:20 AM" names the node that now shows "Cancel 10:30 AM"."""
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Cancel 9:20 AM")
    redraw(fake.page, LATER)
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert refused(err, fake) == (True, 0, [])


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_old_frame_ref_is_refused_once_the_frame_rewrites_its_node(monkeypatch, tmp_path, argv):
    """#355 in the booking widget's cross-site frame: step 1 rewrites its "Help" button to "Cancel booking" in place."""
    fake = FakeChrome()
    booking(fake)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Help")
    redraw(fake.frame, {"Help": "Cancel booking"})
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert refused(err, fake) == (True, 0, [])


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_page_ref_is_refused_when_the_page_rewrites_its_node_while_the_act_waits_its_turn(monkeypatch, tmp_path, argv):
    """#355 during the pacing wait (#309): the list redraws in place after the ref's first check."""
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Cancel 9:20 AM")
    err = paced(monkeypatch, tmp_path, fake, state, act_on(argv, old), lambda: redraw(fake.page, LATER))
    assert refused(err, fake) == (True, 0, [])


def test_old_ref_is_refused_once_the_page_replaces_its_rows(monkeypatch, tmp_path):
    """#355 ?mode=replace: the redraw drops the row nodes and makes new ones in the same document."""
    fake, process = FakeChrome(), Process()
    fake.page = Document(LIST, rows(ROWS), process)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Cancel 9:20 AM")
    fake.page.controls = [(role, name, process.number()) for role, name in rows(["10:30 AM"])]
    err, _, _ = command(monkeypatch, tmp_path, fake, state, ["click", old])
    assert refused(err, fake) == (True, 0, [])


def test_ref_still_clicks_when_the_redraw_left_its_node_showing_the_same(monkeypatch, tmp_path):
    """A redraw that rewrites other rows leaves a ref whose node still shows its name acting on it."""
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    redraw(fake.page, {"Cancel 10:30 AM": "Cancel 11:40 AM"})
    err, _, _ = command(monkeypatch, tmp_path, fake, state, ["click", ref_to(out, "button", "Cancel 9:20 AM")])
    assert err is None, err
    assert fake.pressed == ["Cancel 9:20 AM"]


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_a_snapshot_after_the_redraw_gives_refs_that_act_on_what_they_show(monkeypatch, tmp_path, argv):
    """The way on after a refusal: a new snapshot names the redrawn node by what it shows now."""
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    snapshot(monkeypatch, tmp_path, fake)
    redraw(fake.page, LATER)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, ref_to(out, "button", "Cancel 10:30 AM")))
    assert err is None, err
    assert fake.pressed == ([] if argv[0] == "hover" else ["Cancel 10:30 AM"])


class Unread(FakeChrome):
    """Page script reads other words in a node than Chrome's name for it (#355 r1 verifier, V355-1): a file input that
    holds a file shows its path, and Chrome still names it "Choose File". `reads` = {control name: what page script
    reads there}."""

    def __init__(self, reads):
        super().__init__()
        self.reads = reads

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == page.MISSING_WORDS_JS:
            reads = self.reads.get(self.doc(session_id).name(int(params["objectId"].split("|")[1])))
            if reads is not None:
                return {"result": {"value": "" if reads == params["arguments"][0]["value"] else reads}}
        return await super().send(method, params, session_id=session_id, timeout=timeout)


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_ref_acts_when_page_script_misses_its_name_but_chrome_still_gives_it(monkeypatch, tmp_path, argv):
    """A name page script cannot read is not a redraw: Chrome still names the node "Choose File", so every check of
    the act, its wait included, lets the ref act."""
    fake = Unread({"Choose File": "C:\\fakepath\\upload.txt"})
    fake.page = Document(LIST, [("heading", "Upload"), ("button", "Choose File")], Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    err = paced(monkeypatch, tmp_path, fake, state, act_on(argv, ref_to(out, "button", "Choose File")))
    assert err is None, err
    assert fake.pressed == ([] if argv[0] == "hover" else ["Choose File"])


class Redrawing(FakeChrome):
    """The page runs `redraw` once, right after Chrome handles the first call for which `when(method, params)` holds."""

    def __init__(self, when, redraw):
        super().__init__()
        self.when, self.redraw = when, redraw

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        params = params or {}
        answer = await super().send(method, params, session_id=session_id, timeout=timeout)
        if self.redraw and self.when(method, params):
            self.redraw, redraw = None, self.redraw
            redraw()
        return answer


def mouse_moved(method, params):
    return method == "Input.dispatchMouseEvent" and params.get("type") == "mouseMoved"


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_old_ref_is_refused_when_the_page_rewrites_its_node_while_the_pointer_moves_to_it(monkeypatch, tmp_path,
                                                                                         argv):
    """#355 r1 verifier V355-2: the list redraws in place after the act's last check, as the pointer starts toward
    "Cancel 9:20 AM" (it starts at 600,700, far from the rows). Nothing is pressed."""
    fake = Redrawing(mouse_moved, lambda: redraw(fake.page, LATER))
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, ref_to(out, "button", "Cancel 9:20 AM")))
    assert str(err) == f'stale ref, run snapshot ({ref_to(out, "button", "Cancel 9:20 AM")} no longer shows ' \
                       f'"Cancel 9:20 AM")'
    assert fake.pressed == []


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_old_ref_is_refused_when_the_page_rewrites_its_node_as_the_act_readies_the_tab(monkeypatch, tmp_path, argv):
    """The redraw lands after the act's check that follows its pacing wait, before the pointer moves (as the act
    enables Page): the node is judged again before any input."""
    fake = Redrawing(lambda method, params: method == "Page.enable", lambda: redraw(fake.page, LATER))
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    err = paced(monkeypatch, tmp_path, fake, state, act_on(argv, ref_to(out, "button", "Cancel 9:20 AM")))
    assert refused(err, fake) == (True, 0, [])


def test_old_ref_is_refused_when_the_page_rewrites_its_node_after_the_pointer_reached_it(monkeypatch, tmp_path):
    """The redraw lands after the pointer's last move, before the press: the press is not sent."""
    moves = []

    def after_the_moves(method, params):
        moves.append(mouse_moved(method, params))
        return any(moves) and method == "DOM.getNodeForLocation"

    fake = Redrawing(after_the_moves, lambda: redraw(fake.page, LATER))
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    err, _, _ = command(monkeypatch, tmp_path, fake, state, ["click", ref_to(out, "button", "Cancel 9:20 AM")])
    assert refused(err, fake)[0] and fake.pressed == [], err


@pytest.mark.parametrize("argv", [["click", "{}"], ["hover", "{}"]], ids=lambda a: a[0])
def test_ref_acts_on_a_button_that_shows_another_word_under_the_pointer(monkeypatch, tmp_path, argv):
    """A "Following" button that reads "Unfollow" while the pointer is on it, and "Following" again once it leaves, is
    the node the snapshot named: it is pressed (main presses it too)."""
    fake = Hovering("Following", "Unfollow", lambda x, y: fake.page.at(x, y) == button)
    fake.page = Document(LIST, [("heading", "People you follow"), ("button", "Following")], Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    button = int(ref_to(out, "button", "Following")[1:])
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, ref_to(out, "button", "Following")))
    assert err is None, err
    assert fake.page.name(button) == "Unfollow", "the pointer reached the button"
    assert fake.pressed == ([] if argv[0] == "hover" else ["Unfollow"])


class Hovering(FakeChrome):
    """The page shows the button named `name` as `label` while the pointer is in `area` ((x, y) -> bool: the button,
    or a card around it) and as `name` again once the pointer leaves, as a "Following" button reads "Unfollow" under
    the pointer (#355 r2 verifier, V355-r2-1)."""

    def __init__(self, name, label, area):
        super().__init__()
        self.name, self.label, self.area = name, label, area

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        answer = await super().send(method, params, session_id=session_id, timeout=timeout)
        if mouse_moved(method, params or {}):
            shown = self.label if self.area(params["x"], params["y"]) else self.name
            self.page.controls = [(r, shown if n in (self.name, self.label) else n, b) for r, n, b in self.page.controls]
        return answer


@pytest.mark.parametrize("argv", [["click", "{}"], ["hover", "{}"]], ids=lambda a: a[0])
def test_ref_acts_on_a_button_whose_card_relabels_it_while_the_pointer_is_in_the_card(monkeypatch, tmp_path, argv):
    """The card around a "Following" button shows it as "Unfollow" from the moment the pointer comes into the card,
    before the pointer reaches the button, until it leaves the card. The button is the node the snapshot named: it is
    pressed (main presses it too)."""
    fake = Hovering("Following", "Unfollow", lambda x, y: 0 <= x < 240 and 40 <= y < 100)
    fake.page = Document(LIST, [("heading", "People you follow"), ("button", "Following")], Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Following")
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert err is None, err
    assert fake.page.name(int(old[1:])) == "Unfollow", "the pointer is on the button"
    assert fake.pressed == ([] if argv[0] == "hover" else ["Unfollow"])


@pytest.mark.parametrize("argv", ACTS, ids=lambda a: a[0])
def test_old_ref_is_refused_when_the_page_rewrites_its_node_as_the_pointer_comes_over_it(monkeypatch, tmp_path, argv):
    """#355 r2 verifier V355-r2-2: the list redraws in place in a page task that runs as the pointer comes over the old
    ref's node, which then shows "Cancel 10:30 AM" wherever the pointer goes. Nothing is pressed."""
    def over_the_row(method, params):
        return mouse_moved(method, params) and fake.page.at(params["x"], params["y"]) == row

    fake = Redrawing(over_the_row, lambda: redraw(fake.page, LATER))
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Cancel 9:20 AM")
    row = int(old[1:])
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert str(err) == f'stale ref, run snapshot ({old} no longer shows "Cancel 9:20 AM")'
    assert fake.pressed == []


class Late(FakeChrome):
    """The page runs `change` once, just before Chrome handles the first mousePressed: after abx's last look at the
    node and before the press reaches it (#355 rf2: 3 of 60 loads of the r2 verifier's race, 1 to 2 ms before the
    mousedown). It also answers abx's record of the press: `page.PRESS_JS` arms it on a node with the names the node
    may show, and `page.PRESSED_JS` says whether a node that showed one of them when armed showed none of them when
    the press came."""

    def __init__(self, change):
        super().__init__()
        self.change, self.armed, self.other = change, None, False

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        params = params or {}
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == getattr(page, "PRESS_JS", None):
            doc, node = self.doc(session_id), int(params["objectId"].split("|")[1])
            names = params["arguments"][0]["value"]
            self.armed = (doc, node, names) if doc.name(node) in names else None
            return {"result": {"value": None}}
        if method == "Runtime.evaluate" and params["expression"] == getattr(page, "PRESSED_JS", None):
            other, self.other = self.other, False
            return {"result": {"value": other}}
        if method == "Input.dispatchMouseEvent" and params.get("type") == "mousePressed" and self.change:
            self.change, change = None, self.change
            change()
            if self.armed:
                doc, node, names = self.armed
                self.other = doc.name(node) not in names
        return await super().send(method, params, session_id=session_id, timeout=timeout)


PRESSES = [["click", "{}"], ["type", "{}", "hi"]]


@pytest.mark.parametrize("argv", PRESSES, ids=lambda a: a[0])
def test_old_ref_pressed_as_the_page_rewrites_its_node_exits_1_and_says_it_pressed(monkeypatch, tmp_path, argv):
    """The list redraws in place after abx's last look at "Cancel 9:20 AM" and before the press reaches it, so the
    press lands on the node that now shows "Cancel 10:30 AM". abx exits 1 and says that it pressed the node."""
    fake = Late(lambda: redraw(fake.page, LATER))
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Cancel 9:20 AM")
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert str(err) == f'stale ref, run snapshot ({old} no longer showed "Cancel 9:20 AM" when abx pressed it)'
    assert fake.pressed == ["Cancel 10:30 AM"]


@pytest.mark.parametrize("argv", PRESSES, ids=lambda a: a[0])
def test_ref_pressed_as_its_hover_label_lands_acts(monkeypatch, tmp_path, argv):
    """A "Following" button's hover label "Unfollow" lands after abx's last look and before the press reaches it, and
    undoes once the pointer leaves the button. The press went to the node the snapshot named: abx acts, as main does."""
    class Undoing(Late):
        async def send(self, method, params=None, **kw):
            answer = await super().send(method, params, **kw)
            if mouse_moved(method, params or {}) and self.page.at(params["x"], params["y"]) != button:
                redraw(self.page, {"Unfollow": "Following"})
            return answer

    fake = Undoing(lambda: redraw(fake.page, {"Following": "Unfollow"}))
    fake.page = Document(LIST, [("heading", "People you follow"), ("button", "Following")], Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Following")
    button = int(old[1:])
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert err is None, err
    assert fake.pressed == ["Unfollow"]


@pytest.mark.parametrize("argv", PRESSES, ids=lambda a: a[0])
def test_ref_pressed_as_the_page_rewrites_its_hover_labelled_node_exits_1(monkeypatch, tmp_path, argv):
    """The "Following" button reads "Unfollow" while the pointer is on it, so abx learns that label before the press.
    Then the page rewrites the button to "Message" after abx's last look and before the press reaches it. abx exits 1
    and says that it pressed the node."""
    class Labelled(Late):
        async def send(self, method, params=None, **kw):
            answer = await super().send(method, params, **kw)
            if mouse_moved(method, params or {}) and self.page.name(button) in ("Following", "Unfollow"):
                on = self.page.at(params["x"], params["y"]) == button
                redraw(self.page, {"Following": "Unfollow"} if on else {"Unfollow": "Following"})
            return answer

    fake = Labelled(lambda: redraw(fake.page, {"Following": "Message", "Unfollow": "Message"}))
    fake.page = Document(LIST, [("heading", "People you follow"), ("button", "Following")], Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Following")
    button = int(old[1:])
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert str(err) == f'stale ref, run snapshot ({old} no longer showed "Following" when abx pressed it)'
    assert fake.pressed == ["Message"]


class Leaving(Late):
    """`Late`, whose press loads a new page when it is released, as a click on a result's link does: `load` makes that
    page's document. The note of the press stays with the old document, so a read of it after the release finds
    none."""

    def __init__(self, change, load):
        super().__init__(change)
        self.load = load

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        answer = await super().send(method, params, session_id=session_id, timeout=timeout)
        if method == "Input.dispatchMouseEvent" and (params or {}).get("type") == "mouseReleased" and self.load:
            self.load, load = None, self.load
            self.page, self.armed, self.other = load(), None, False
        return answer


@pytest.mark.parametrize("argv", PRESSES, ids=lambda a: a[0])
def test_old_ref_pressed_as_the_page_rewrites_its_node_exits_1_when_the_press_loads_a_page(monkeypatch, tmp_path,
                                                                                         argv):
    """The list redraws in place after abx's last look at "Cancel 9:20 AM" and before the press reaches it, and the
    press loads the page of the row it reached, "Cancel 10:30 AM". abx exits 1 and says that it pressed the node."""
    process = Process()
    fake = Leaving(lambda: redraw(fake.page, LATER), lambda: Document(STEP1, [("heading", "10:30 AM")], process))
    fake.page = Document(LIST, rows(ROWS), process)
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Cancel 9:20 AM")
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert str(err) == f'stale ref, run snapshot ({old} no longer showed "Cancel 9:20 AM" when abx pressed it)'
    assert fake.pressed == ["Cancel 10:30 AM"]


class Looking(Late):
    """`Late`, whose page also runs `look` once just before Chrome handles abx's last look at the node before the press
    (`page.PRESS_JS`), and answers that look as page script would: whether the node shows one of the names."""

    def __init__(self, change, look):
        super().__init__(change)
        self.look = look

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        params = params or {}
        if method == "Runtime.callFunctionOn" and params["functionDeclaration"] == getattr(page, "PRESS_JS", None):
            if self.look:
                self.look, look = None, self.look
                look()
            await super().send(method, params, session_id=session_id, timeout=timeout)
            shows = self.doc(session_id).name(int(params["objectId"].split("|")[1]))
            return {"result": {"value": shows in params["arguments"][0]["value"]}}
        return await super().send(method, params, session_id=session_id, timeout=timeout)


@pytest.mark.parametrize("argv", PRESSES, ids=lambda a: a[0])
def test_old_ref_is_refused_when_the_page_rewrites_its_node_as_abx_takes_its_last_look(monkeypatch, tmp_path, argv):
    """The list redraws in place just as abx takes its last look at "Cancel 9:20 AM" before the press, so that look
    sees "Cancel 10:30 AM". Nothing is pressed."""
    fake = Looking(None, lambda: redraw(fake.page, LATER))
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Cancel 9:20 AM")
    err, _, _ = command(monkeypatch, tmp_path, fake, state, act_on(argv, old))
    assert str(err) == f'stale ref, run snapshot ({old} no longer shows "Cancel 9:20 AM")'
    assert fake.pressed == []


class Closing(FakeChrome):
    """The page closes its tab when the press is released, as a picker's window.close() does (#146): every later call
    on the tab's session gets Chrome's "Session with given id not found"."""

    def __init__(self):
        super().__init__()
        self.closed = False

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        if self.closed:
            raise CDPError(f"{method}: Session with given id not found.", -32001)
        answer = await super().send(method, params, session_id=session_id, timeout=timeout)
        self.closed = method == "Input.dispatchMouseEvent" and (params or {}).get("type") == "mouseReleased"
        return answer


def test_ref_press_whose_tab_closes_returns_to_the_act(monkeypatch, tmp_path):
    """A ref's press that closes its tab returns to the act, which continues in the opener (#146): abx reads nothing
    more on the closed tab first."""
    fake = Closing()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    err, _, _ = command(monkeypatch, tmp_path, fake, state, ["click", ref_to(out, "button", "Cancel 9:20 AM")])
    assert err is None, err
    assert fake.pressed == ["Cancel 9:20 AM"]
