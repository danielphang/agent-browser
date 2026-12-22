"""#349: `wait --ref REF --state STATE` waits until the ref's node is in STATE as `snapshot` prints its states (enabled,
disabled, expanded, collapsed, checked, unchecked); `wait --ref REF --value TEXT` until the node's value holds TEXT.
The ref is checked as an act checks it, so a ref from another document is refused, also once a load comes during the
wait. On a timeout abx exits 1 and names the state the node is in. `--ref` goes with exactly one of `--state` and
`--value`; anything else is a usage error (exit 2). The fake Chrome answers the calls a wait makes on a page whose
node 12 changes at a set time, and refuses any other call, so a wait that sent input would fail. The real-Chrome proof
is stealth-check/t_abx.py on waitstate.html."""
import asyncio
import json
import time

import pytest

from abx import cli
from abx.cdp import CDPError
from abx.page import Tab

URL = "http://127.0.0.1:8771/waitstate.html"
OK = (0, f"url={URL} title=Flight booking")
DOC = 1797901016847.5  # the document the snapshot read (performance.timeOrigin)
ROOT = {"nodeId": "1", "backendDOMNodeId": 1, "ignored": False, "role": {"type": "internalRole", "value": "RootWebArea"},
        "name": {"type": "computedString", "value": "Flight booking"}, "childIds": ["2"]}
TYPES = {"disabled": "boolean", "expanded": "booleanOrUndefined", "checked": "tristate"}


def ax(role, name, value=None, ignored=False, **states):
    """AX node 12 as Chrome sends it: disabled a boolean, expanded booleanOrUndefined, checked a tristate string."""
    node = {"nodeId": "2", "backendDOMNodeId": 12, "ignored": ignored, "role": {"type": "role", "value": role},
            "name": {"type": "computedString", "value": name},
            "properties": [{"name": k, "value": {"type": TYPES[k], "value": v}} for k, v in states.items()]}
    if value is not None:
        node["value"] = {"type": "string", "value": value}
    return node


def page(node, doc=DOC, detached=(), freed=(), frame=True):
    """What the page is at one time: its document; node 12's AX node (None: not in the AX tree); the backend ids no
    longer in their document (`detached`) or gone altogether (`freed`: DOM.resolveNode refuses them); and whether
    frame F1 is still there."""
    return {"doc": doc, "node": node, "detached": detached, "freed": freed, "frame": frame}


class Chrome:
    """A page that is `before` until `at` s after this is made, then `after`. Frame F1 holds `frame_node` as its node
    12; node 7 of the page is its <iframe>. Each AX read takes `ax_secs`. The one function abx calls on a node asks
    whether it is still in its document."""

    def __init__(self, before, after=None, at=0.0, ax_secs=0.0, frame_node=None):
        self.before, self.after, self.change = before, after or before, time.monotonic() + at
        self.ax_secs, self.frame_node, self.ax_reads = ax_secs, frame_node, []

    async def attach(self, target_id):
        return f"session-{target_id}"

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        params = params or {}
        now = self.before if time.monotonic() < self.change else self.after
        if session_id == "session-F1" and not now["frame"]:
            raise CDPError(f"{method}: Session with given id not found.", -32001)
        if params.get("frameId") == "F1" and not now["frame"]:
            raise CDPError(f"{method}: Frame with the given frameId is not found.", -32000)
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        if method == "Runtime.evaluate":
            if params["expression"] == cli.DOC_JS:
                return {"result": {"value": [now["doc"], 200]}}
            assert params["expression"] == "[location.href, document.title]", params["expression"]
            return {"result": {"value": [URL, "Flight booking"]}}
        if method == "Accessibility.getFullAXTree":
            start = time.monotonic()
            await asyncio.sleep(self.ax_secs)
            self.ax_reads.append((start, time.monotonic()))
            shown = self.frame_node if params.get("frameId") == "F1" or session_id == "session-F1" else now["node"]
            return {"nodes": [ROOT] + ([shown] if shown else [])}
        if method == "DOM.resolveNode":
            if params["backendNodeId"] in now["freed"]:
                raise CDPError("DOM.resolveNode: No node with given id found", -32000)
            return {"object": {"objectId": str(params["backendNodeId"])}}
        if method == "Runtime.callFunctionOn":
            return {"result": {"value": int(params["objectId"]) not in now["detached"]}}
        raise AssertionError(f"a wait sent {method}")


def wait(tmp_path, chrome, *argv, snapshot=None):
    """`abx wait <argv>` after a snapshot of `chrome`'s page: (exit code, output, seconds it took)."""
    run = cli.Run(cli.parser().parse_args(["wait", *argv]), {"ABX_HOME": str(tmp_path)})
    run.cdp, run.tab = chrome, Tab(chrome, "T", "S")
    run.state = {"snapshot": snapshot or {"targetId": "T", "doc": DOC}}
    start = time.monotonic()
    try:
        asyncio.run(run.cmd_wait())
    except cli.Fail as e:
        return e.code, f"error: {e}", time.monotonic() - start
    return 0, "\n".join(run.lines), time.monotonic() - start


@pytest.mark.parametrize("state, role, before, after", [
    ("enabled", "button", {"disabled": True}, {}),
    ("disabled", "button", {}, {"disabled": True}),
    ("expanded", "button", {"expanded": False}, {"expanded": True}),
    ("collapsed", "button", {"expanded": True}, {"expanded": False}),
    ("checked", "checkbox", {"checked": "false"}, {"checked": "true"}),
    ("unchecked", "checkbox", {"checked": "true"}, {"checked": "false"}),
    ("checked", "checkbox", {"checked": "mixed"}, {"checked": "true"})])
def test_wait_ref_returns_within_half_a_second_of_the_node_reaching_the_state(tmp_path, state, role, before, after):
    chrome = Chrome(page(ax(role, "Continue", **before)), page(ax(role, "Continue", **after)), at=1.0)
    code, out, secs = wait(tmp_path, chrome, "--ref", "e12", "--state", state, "--timeout", "5")
    assert (code, out) == OK
    assert 1.0 <= secs < 1.5


def test_wait_ref_returns_at_once_when_the_node_is_already_in_the_state(tmp_path):
    code, out, secs = wait(tmp_path, Chrome(page(ax("button", "Continue"))), "--ref", "e12", "--state", "enabled")
    assert (code, out) == OK
    assert secs < 0.5


@pytest.mark.parametrize("state, node, now", [
    ("enabled", ax("button", "Continue", disabled=True), 'button "Continue" (disabled)'),
    ("disabled", ax("button", "Continue"), 'button "Continue"'),
    ("expanded", ax("button", "Fare details", expanded=False), 'button "Fare details"'),
    ("collapsed", ax("button", "Fare details", expanded=True), 'button "Fare details" (expanded)'),
    ("checked", ax("checkbox", "Window seat", checked="false"), 'checkbox "Window seat"'),
    ("unchecked", ax("checkbox", "Window seat", checked="true"), 'checkbox "Window seat" (checked)'),
    ("checked", ax("checkbox", "Window seat", checked="mixed"), 'checkbox "Window seat" (mixed)'),
    ("unchecked", ax("checkbox", "Window seat", checked="mixed"), 'checkbox "Window seat" (mixed)')])
def test_wait_ref_times_out_naming_the_state_the_node_is_in(tmp_path, state, node, now):
    code, out, _ = wait(tmp_path, Chrome(page(node)), "--ref", "e12", "--state", state, "--timeout", "1")
    assert (code, out) == (1, f"error: timeout: e12 not {state} after 1 s; now: {now}")


@pytest.mark.parametrize("state", ["collapsed", "unchecked"])
def test_a_node_with_no_such_state_never_counts_as_its_off_side(tmp_path, state):
    """A plain button has no expanded or checked state: a wait for it to be collapsed or unchecked must not end in ok."""
    code, out, _ = wait(tmp_path, Chrome(page(ax("button", "Continue"))), "--ref", "e12", "--state", state,
                        "--timeout", "1")
    assert (code, out) == (1, f'error: timeout: e12 not {state} after 1 s; now: button "Continue"')


@pytest.mark.parametrize("text", ["SFO", "San Francisco", "SFO San", "SFO  San\tFrancisco"])
def test_wait_ref_value_returns_once_the_value_holds_the_text(tmp_path, text):
    chrome = Chrome(page(ax("textbox", "From", value="")), page(ax("textbox", "From", value="SFO\n San Francisco")),
                    at=1.0)
    code, out, secs = wait(tmp_path, chrome, "--ref", "e12", "--value", text, "--timeout", "5")
    assert (code, out) == OK
    assert 1.0 <= secs < 1.5


def test_wait_ref_value_times_out_naming_the_value_the_node_has(tmp_path):
    code, out, _ = wait(tmp_path, Chrome(page(ax("textbox", "From", value="SFO"))), "--ref", "e12", "--value", "LAX",
                        "--timeout", "1")
    assert (code, out) == (1, 'error: timeout: "LAX" not in the value of e12 after 1 s; now: textbox "From" = "SFO"')


def test_wait_ref_value_is_not_the_name(tmp_path):
    code, out, _ = wait(tmp_path, Chrome(page(ax("textbox", "From SFO", value=""))), "--ref", "e12", "--value", "SFO",
                        "--timeout", "1")
    assert (code, out) == (1, 'error: timeout: "SFO" not in the value of e12 after 1 s; now: textbox "From SFO"')


@pytest.mark.parametrize("node", [None, ax("button", "Continue", ignored=True)])
def test_a_node_the_page_hides_is_in_no_state(tmp_path, node):
    code, out, _ = wait(tmp_path, Chrome(page(node)), "--ref", "e12", "--state", "enabled", "--timeout", "1")
    assert (code, out) == (1, "error: timeout: e12 not enabled after 1 s; now: hidden")


def test_wait_ref_returns_once_a_hidden_node_shows_in_the_state(tmp_path):
    chrome = Chrome(page(None), page(ax("button", "Continue")), at=1.0)
    code, out, secs = wait(tmp_path, chrome, "--ref", "e12", "--state", "enabled", "--timeout", "5")
    assert (code, out) == OK
    assert 1.0 <= secs < 1.5


def test_wait_ref_refuses_a_ref_from_another_document(tmp_path):
    """The page now shows another document, whose node 12 is enabled: the ref named a node of the old one."""
    chrome = Chrome(page(ax("button", "Pay now"), doc=DOC + 1))
    code, out, secs = wait(tmp_path, chrome, "--ref", "e12", "--state", "enabled", "--timeout", "5")
    assert (code, out) == (1, "error: stale ref, run snapshot")
    assert secs < 0.5


def test_wait_ref_refuses_the_ref_once_another_document_loads_during_the_wait(tmp_path):
    """The new document's node 12 is another element, already enabled: abx must not take it for the ref's node."""
    chrome = Chrome(page(ax("button", "Continue", disabled=True)), page(ax("button", "Pay now"), doc=DOC + 1), at=1.0)
    code, out, secs = wait(tmp_path, chrome, "--ref", "e12", "--state", "enabled", "--timeout", "5")
    assert (code, out) == (1, "error: stale ref, run snapshot")
    assert secs < 1.5


@pytest.mark.parametrize("gone", [{"detached": {12}}, {"freed": {12}}])
def test_wait_ref_refuses_a_node_removed_from_the_page(tmp_path, gone):
    """Removed but still in memory (detached), or gone altogether (freed): either way the ref is stale."""
    chrome = Chrome(page(ax("button", "Continue", disabled=True)), page(None, **gone), at=1.0)
    code, out, secs = wait(tmp_path, chrome, "--ref", "e12", "--state", "enabled", "--timeout", "5")
    assert (code, out) == (1, "error: stale ref, run snapshot")
    assert secs < 1.5


def frames(oopif):
    """A snapshot that listed frame F1 (key 1), held by node 7 of the page, in process or out of it."""
    return {"targetId": "T", "doc": DOC, "frames": [{"frame": "F1", "owner": 7, "parent": 0, "oopif": oopif,
                                                     "doc": DOC if oopif else None}]}


@pytest.mark.parametrize("oopif", [False, True])
def test_wait_ref_reads_a_frame_refs_node_in_its_frame(tmp_path, oopif):
    """Node 12 of the page is disabled; node 12 of its frame 1 is enabled."""
    chrome = Chrome(page(ax("button", "Continue", disabled=True)), frame_node=ax("button", "Continue"))
    assert wait(tmp_path, chrome, "--ref", "f1e12", "--state", "enabled", "--timeout", "1",
                snapshot=frames(oopif))[:2] == OK
    code, out, _ = wait(tmp_path, chrome, "--ref", "e12", "--state", "enabled", "--timeout", "1",
                        snapshot=frames(oopif))
    assert (code, out) == (1, 'error: timeout: e12 not enabled after 1 s; now: button "Continue" (disabled)')


@pytest.mark.parametrize("oopif", [False, True])
def test_wait_ref_refuses_a_frame_ref_once_its_iframe_has_left_the_page(tmp_path, oopif):
    """In process, Chrome no longer knows the frame's id; out of process, the frame's session is gone (Chrome's answers:
    evidence/issues/349-wait-state/r1-coder/prototype/frame-gone.txt, prototype2/oopif-gone-trace.txt)."""
    chrome = Chrome(page(ax("button", "Continue")), page(ax("button", "Continue"), frame=False), at=1.0,
                    frame_node=ax("button", "Continue", disabled=True))
    code, out, secs = wait(tmp_path, chrome, "--ref", "f1e12", "--state", "enabled", "--timeout", "5",
                           snapshot=frames(oopif))
    assert (code, out) == (1, "error: stale ref, run snapshot")
    assert secs < 1.5


def test_a_slow_accessibility_tree_is_read_at_most_about_a_tenth_of_the_wait(tmp_path):
    """TELLS B14: Chrome builds the AX tree on the page's main thread (about 1 s on a 16 000-element page), so the page
    stalls for each read. Here each read takes 0.2 s."""
    chrome = Chrome(page(ax("button", "Continue", disabled=True)), ax_secs=0.2)
    code, _, secs = wait(tmp_path, chrome, "--ref", "e12", "--state", "enabled", "--timeout", "3")
    busy = sum(end - start for start, end in chrome.ax_reads)
    assert code == 1
    assert len(chrome.ax_reads) >= 2 and busy <= 0.1 * secs + 0.2


def test_a_slow_tree_still_shows_a_change_that_comes_just_before_the_timeout(tmp_path):
    """Each read takes 0.2 s, so the wait reads the tree about every 2 s. Continue is enabled at 2.5 s, half a second
    before the 3 s timeout: the wait must still see it (r1-verifier V1: on a 16 000-element page the wait timed out
    3.3 s after the change, naming the state read before it)."""
    chrome = Chrome(page(ax("button", "Continue", disabled=True)), page(ax("button", "Continue")), at=2.5, ax_secs=0.2)
    code, out, secs = wait(tmp_path, chrome, "--ref", "e12", "--state", "enabled", "--timeout", "3")
    assert (code, out) == OK
    assert secs < 3.6


def test_the_timeout_names_the_state_the_node_is_in_at_the_timeout(tmp_path):
    """Each read takes 0.2 s. Fare details is enabled at 2.5 s and never expands: the 3 s timeout must not name the
    disabled state of an earlier read."""
    chrome = Chrome(page(ax("button", "Fare details", disabled=True, expanded=False)),
                    page(ax("button", "Fare details", expanded=False)), at=2.5, ax_secs=0.2)
    code, out, _ = wait(tmp_path, chrome, "--ref", "e12", "--state", "expanded", "--timeout", "3")
    assert (code, out) == (1, 'error: timeout: e12 not expanded after 3 s; now: button "Fare details"')


@pytest.mark.parametrize("argv", [
    ["--ref", "e12"], ["--state", "enabled"], ["--value", "SFO"], ["--ref", "e12", "--text", "Continue"],
    ["--ref", "e12", "--gone", "Searching…"], ["--ref", "e12", "--url", "sort=price"],
    ["--ref", "e12", "--state", "enabled", "--value", "SFO"], ["--ref", "e12", "--state", "open"],
    ["--ref", "12", "--state", "enabled"], ["--text", "Continue", "--state", "enabled"],
    ["--url", "sort=price", "--value", "SFO"]])
def test_ref_goes_with_exactly_one_of_state_and_value_and_nothing_else(argv):
    with pytest.raises(SystemExit) as e:
        cli.main(["wait", *argv])
    assert e.value.code == 2


@pytest.mark.parametrize("argv, args", [
    (["--ref", "e12", "--state", "enabled"], {"ref": "e12", "state": "enabled", "timeout": 15.0}),
    (["--ref", "f2e5", "--value", "SFO", "--timeout", "5"], {"ref": "f2e5", "value": "SFO", "timeout": 5.0})])
def test_the_action_log_row_of_a_ref_wait_names_the_ref_and_what_it_waited_for(tmp_path, argv, args):
    run = cli.Run(cli.parser().parse_args(["wait", *argv]), {"ABX_HOME": str(tmp_path)})
    cli.log_row(run, "ok", 0.0)
    (row,) = [json.loads(ln) for ln in next(tmp_path.glob("runs/*/actions.jsonl")).read_text().splitlines()]
    assert row["args"] == args
