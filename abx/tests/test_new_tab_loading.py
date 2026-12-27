"""#336: a click on a target=_blank link to a slow site opens a tab that shows Chrome's empty first document until the
site's page arrives. Chrome answers reads there at once (it holds them only in a tab whose page has committed, #235),
so abx took that document for the page: `new tab: about:blank`, `url=about:blank title=`, an empty snapshot. Until the
first page commits, the tab's one history entry has no URL, while abx's own about:blank window has the entry
about:blank (evidence/issues/336-newtab-about-blank/r1-coder/repro/probe-main-pending.txt, probe-main-edges.txt).
Drives cli.main against a fake Chrome on a local websocket that answers as Chrome 159 did there. No Chrome needed."""
import functools
import json
import threading

import pytest
from websockets.sync.server import serve

from abx import chrome, cli
from abx.page import FRAMES_SEEN_JS, SETTLE_JS, TEXT_JS

START, SLOW = "http://127.0.0.1:8771/blank.html", "http://127.0.0.1:8771/slow20"
GONE = {"code": -32001, "message": "Session with given id not found."}
STILL_LOADING = "error: the page is still loading"


class Page:
    """A tab. Once a page has committed there it shows `url`, `title` and `text`. Before that (`url` None) it shows
    Chrome's empty first document, which reads as about:blank and whose history entry has no URL, while its first
    navigation is on its way to `loading`. Chrome lists such a tab at `loading` until a read reaches the empty
    document, then at "" (probe-main-pending.txt)."""

    def __init__(self, url=None, title="", text="", opener=None, loading=None):
        self.url, self.title, self.text, self.opener, self.loading = url, title, text, opener, loading
        self.read = False

    def target(self, tid):
        url = self.url if self.url is not None else "" if self.read else self.loading
        return {"targetId": tid, "type": "page", "url": url, "title": self.title, "attached": False,
                **({"openerId": self.opener} if self.opener else {})}

    def arrive(self):
        self.url, self.title, self.text = self.loading, "Slow page", "took 20 s"

    def answer(self, method, params):
        href = self.url or "about:blank"
        if method == "Page.getNavigationHistory":
            return {"currentIndex": 0, "entries": [{"id": 1, "url": self.url or ""}]}
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        if method == "Page.getLayoutMetrics":
            return {"cssVisualViewport": {"clientWidth": 1200, "clientHeight": 800, "pageX": 0, "pageY": 0}}
        if method == "Accessibility.getFullAXTree":
            text = [{"nodeId": "2", "parentId": "1", "role": {"value": "StaticText"}, "name": {"value": self.text},
                     "backendDOMNodeId": 5, "childIds": []}] if self.text else []
            return {"nodes": [{"nodeId": "1", "role": {"value": "RootWebArea"}, "name": {"value": self.title},
                               "backendDOMNodeId": 1, "childIds": [n["nodeId"] for n in text]}, *text]}
        if method != "Runtime.evaluate":
            return {}
        self.read = self.read or self.url is None
        expr = params["expression"]
        value = {cli.DOC_JS: [2.0 if self.url else 1.5, 200 if self.url else 0],
                 SETTLE_JS: [href, len(self.text), "complete", 0], "[location.href, document.title]": [href, self.title],
                 cli.TRANSFER_JS: 1234 if self.url else 0, cli.AGE_JS: 5.0, FRAMES_SEEN_JS: "", TEXT_JS: self.text,
                 cli.LOAD_ERROR_JS: False}.get(expr)
        if expr.startswith("[document.title, "):
            value = [self.title, []]
        return {"result": {"value": value}}


class FakeChrome:
    """Tabs {id: Page}. A mouse release in tab A opens tab N, opened by A and loading SLOW, as a target=_blank link
    does; N's page arrives `arrive_s` after the release (None: not within the test). Page.close closes a tab."""

    def __init__(self, tabs, arrive_s=None):
        self.tabs, self.arrive_s, self.sessions = tabs, arrive_s, {}

    def handler(self, ws):
        for raw in ws:
            msg = json.loads(raw)
            method, params, reply = msg["method"], msg.get("params", {}), {"id": msg["id"]}
            if "sessionId" not in msg:
                reply["result"] = self.browser(method, params)
            elif (tid := self.sessions[msg["sessionId"]]) not in self.tabs:
                reply["error"] = GONE
            else:
                reply.update(result=self.tabs[tid].answer(method, params), sessionId=msg["sessionId"])
                if method == "Page.close":
                    del self.tabs[tid]
                elif tid == "A" and method == "Input.dispatchMouseEvent" and params["type"] == "mouseReleased":
                    self.open_new_tab()
            ws.send(json.dumps(reply))

    def browser(self, method, params):
        if method == "Target.getTargets":
            return {"targetInfos": [page.target(tid) for tid, page in list(self.tabs.items())]}
        if method == "Target.attachToTarget":
            self.sessions["S-" + params["targetId"]] = params["targetId"]
            return {"sessionId": "S-" + params["targetId"]}
        return {}

    def open_new_tab(self):
        self.tabs["N"] = Page(opener="A", loading=SLOW)
        if self.arrive_s is not None:
            timer = threading.Timer(self.arrive_s, self.tabs["N"].arrive)
            timer.daemon = True
            timer.start()


def opener():
    return Page(START, "Blank", "New tab page")


@pytest.fixture
def fake_chrome(monkeypatch, tmp_path):
    """Returns a function that starts the fake Chrome with `tabs`, the agent's tab being `current`."""
    box = {}

    def handler(ws):
        box["chrome"].handler(ws)

    with serve(handler, "127.0.0.1", 0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.socket.getsockname()[1]
        monkeypatch.setattr(chrome, "ensure", lambda *a: f"ws://127.0.0.1:{port}/devtools/browser/fake")
        monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)
        monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
        monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
        monkeypatch.setattr(cli.CDP, "connect", functools.partial(cli.CDP.connect, timeout=3))
        monkeypatch.setattr(cli.sys, "platform", "darwin")
        for name in ("ABX_PROFILE",):
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv("ABX_HOME", str(tmp_path))
        monkeypatch.setenv("ABX_PORT", str(port))
        monkeypatch.setenv("ABX_AGENT", "shopper")
        monkeypatch.setenv("ABX_PACE", "0")
        (tmp_path / "agents").mkdir()

        def start(tabs, current="A", arrive_s=None, **state):
            box["chrome"] = FakeChrome(tabs, arrive_s)
            (tmp_path / "agents" / "shopper.json").write_text(
                json.dumps({"targetId": current, "seen": list(tabs), **state}))
            return box["chrome"]
        yield start


def run_abx(argv, capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    return e.value.code, capsys.readouterr().out.splitlines()


def test_click_that_opens_a_tab_whose_page_has_not_arrived_says_it_is_still_loading(fake_chrome, capsys):
    """The issue's flow: the act names the URL the new tab is loading and ends with the url=? line, not about:blank."""
    fake_chrome({"A": opener()})
    code, out = run_abx(["click", "10,10"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert f"new tab: {SLOW}" in out
    assert out[-1] == "url=? (page still loading; run snapshot)"
    assert not any("about:blank" in line for line in out), out


@pytest.mark.parametrize("command", ["snapshot", "text"])
def test_reading_a_tab_whose_page_has_not_arrived_says_it_is_still_loading(fake_chrome, capsys, command):
    """The next command in that tab: the empty document is not the page (main: exit 0 with `about:blank · `)."""
    fake_chrome({"A": opener(), "N": Page(opener="A", loading=SLOW)}, current="N", opener="A", url=SLOW)
    code, out = run_abx([command], capsys)
    assert code == 1, out
    assert out[0].startswith(STILL_LOADING), out


def test_back_from_a_tab_whose_page_has_not_arrived_closes_it_and_names_the_page_it_was_loading(fake_chrome, capsys):
    """Chrome lists the tab at "" once abx has read it, so the name comes from where the click left it."""
    fake = fake_chrome({"A": opener(), "N": Page(opener="A", loading=SLOW)}, current="N", opener="A", url=SLOW)
    fake.tabs["N"].read = True
    code, out = run_abx(["back"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert f"closed tab: {SLOW}" in out
    assert out[-1] == f"url={START} title=Blank"
    assert "N" not in fake.tabs


def test_the_page_is_read_once_it_arrives(fake_chrome, capsys):
    """The click, then snapshot while the page is on its way, then snapshot once it has arrived."""
    fake = fake_chrome({"A": opener()}, arrive_s=None)
    run_abx(["click", "10,10"], capsys)
    code, out = run_abx(["snapshot"], capsys)
    assert code == 1 and out[0].startswith(STILL_LOADING), out
    fake.tabs["N"].arrive()
    code, out = run_abx(["snapshot"], capsys)
    assert (code, out[:3]) == (0, ["ok", f"{SLOW} · Slow page", '- StaticText "took 20 s" [e5]']), out


def test_a_page_that_arrives_during_the_click_is_reported(fake_chrome, capsys):
    """A site that answers before the act ends: the url line names its page."""
    fake_chrome({"A": opener()}, arrive_s=0.0)
    code, out = run_abx(["click", "10,10"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert f"new tab: {SLOW}" in out
    assert out[-1] == f"url={SLOW} title=Slow page"


def test_a_window_on_about_blank_is_still_read_as_about_blank(fake_chrome, capsys):
    """abx's own fresh window: Chrome navigated it to about:blank, so its history entry has that URL and it is a page
    (probe-main-edges.txt, agentblank)."""
    fake_chrome({"A": Page("about:blank")})
    assert run_abx(["snapshot"], capsys) == (0, ["ok", "about:blank · "])
    assert run_abx(["text"], capsys) == (0, ["ok", ""])


def test_a_tab_a_page_script_opened_names_its_url_as_a_question_mark_until_its_page_arrives(fake_chrome, capsys):
    """window.open('/slow20'): Chrome lists that tab at "" from its first listing, so abx knows no URL for it
    (evidence/issues/336-newtab-about-blank/r1-verifier/repro/jsopen-watch/probe-log.txt). The click and `back` print
    `?` there, as `url=?` does, never an empty URL (r1: `new tab: ` and `closed tab: `)."""
    fake = fake_chrome({"A": opener()})
    fake.open_new_tab = lambda: fake.tabs.update(N=Page(opener="A", loading=""))
    code, out = run_abx(["click", "10,10"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert "new tab: ?" in out
    assert out[-1] == "url=? (page still loading; run snapshot)"
    code, out = run_abx(["back"], capsys)
    assert (code, out[0]) == (0, "ok"), out
    assert "closed tab: ?" in out
    assert out[-1] == f"url={START} title=Blank"


@pytest.mark.parametrize("command", ["snapshot", "text"])
def test_reading_a_tab_with_no_page_says_its_link_may_have_led_to_no_page(fake_chrome, capsys, command):
    """A link to a 204 No Content opens a tab that Chrome shows as it shows one whose page is on its way, and its page
    never comes (evidence/issues/336-newtab-about-blank/r1-verifier/repro/vprobe-branch.txt, nocontent). The error
    says both, and how to leave the tab."""
    fake_chrome({"A": opener(), "N": Page(opener="A", loading=SLOW)}, current="N", opener="A", url=SLOW)
    code, out = run_abx([command], capsys)
    assert code == 1, out
    assert out[0].startswith(STILL_LOADING), out
    assert "led to no page" in out[0] and "abx back" in out[0], out
