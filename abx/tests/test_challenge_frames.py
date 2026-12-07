"""#179: the challenge check sees a captcha frame page script cannot list, such as one inside a closed shadow root (as
Cloudflare Turnstile is believed to embed its frame), when it is out of process, as a vendor's frame is (another
site, so Chrome runs it in its own process): Target.getTargets has its URL and parent. Only then is the page's AX tree
read to find its <iframe> (TELLS B14: an AX read stalls a big page). A fake Chrome stands in for one tab; each command
runs as cli.main runs it."""
import asyncio

import pytest

from abx import chrome, cli, page

PAGE = "https://shop.test/login"
TURNSTILE = "https://challenges.cloudflare.com/cdn-cgi/challenge-platform/h/b/turnstile/if/ov2/av0/rcv/x/0x4AAA/auto"
SEEN = {"width": 300, "height": 65, "visible": True, "right": 316, "bottom": 160}  # as FRAME_JS measures a shown frame


class FakeChrome:
    """Tab T at PAGE. `listed`: the frames page script lists (FRAMES_JS). The captcha frame V, at `url`, is the page's
    child, out of process (an `iframe` target). The AX tree lists its <iframe> (backend 9) unless `hidden` (AX leaves
    out visibility:hidden frames); FRAME_JS measures that element as `facts`."""

    def __init__(self, listed=(), url=TURNSTILE, hidden=False, facts=SEEN):
        self.listed, self.url, self.hidden, self.facts = list(listed), url, hidden, facts
        self.sent, self.attached, self.handlers = [], [], {}

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        params = params or {}
        self.sent.append((session_id, method, params))
        if method == "Target.getTargets":
            infos = [{"targetId": "T", "type": "page", "url": PAGE}]
            if self.url:
                infos.append({"targetId": "V", "type": "iframe", "url": self.url, "parentFrameId": "T"})
            return {"targetInfos": infos}
        if method == "Target.createTarget":
            return {"targetId": "T"}
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "Accessibility.getFullAXTree":
            iframe = [] if self.hidden or not self.url else [
                {"nodeId": "3", "role": {"value": "Iframe"}, "ignored": False, "backendDOMNodeId": 9, "childIds": []}]
            return {"nodes": [{"nodeId": "1", "role": {"value": "RootWebArea"}, "name": {"value": "Sign in"},
                               "ignored": False, "backendDOMNodeId": 1, "childIds": [n["nodeId"] for n in iframe]},
                              *iframe]}
        if method == "DOM.describeNode":
            return {"node": {"backendNodeId": params["backendNodeId"], "nodeName": "IFRAME", "frameId": "V"}}
        if method == "DOM.resolveNode":
            return {"object": {"objectId": f"node-{params['backendNodeId']}"}}
        if method == "Runtime.callFunctionOn":
            assert params["functionDeclaration"] == page.FRAME_JS and params["objectId"] == "node-9", params
            return {"result": {"value": {"src": self.url, **self.facts}}}
        if method == "Runtime.evaluate":
            values = {cli.DOC_JS: [1.0, 200], "[location.href, document.title]": [PAGE, "Sign in"],
                      f"[document.title, {page.FRAMES_JS}]": ["Sign in", self.listed],
                      page.SETTLE_JS: [PAGE, 9, "complete", 0]}
            return {"result": {"value": values.get(params["expression"])}}
        return {}

    async def attach(self, target_id):
        self.attached.append(target_id)
        return "S-" + target_id

    async def close(self):
        pass

    def ax_reads(self):
        return [p for _, m, p in self.sent if m == "Accessibility.getFullAXTree"]


@pytest.fixture
def connect(monkeypatch):
    """`connect(fake)`: every command talks to `fake`. ABX_PORT alone (see `command`) means no profile check."""
    monkeypatch.setattr(chrome, "ensure", lambda port, profile: "ws://fake")
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)

    def use(fake):
        async def connected(url, **kw):
            return fake
        monkeypatch.setattr(cli.CDP, "connect", connected)
        return fake
    return use


def command(home, *argv):
    """`abx <argv>`: (output lines, exit code)."""
    run = cli.Run(cli.parser().parse_args(argv), {"ABX_HOME": str(home), "ABX_PORT": "9399", "ABX_PACE": "0"})
    run.state_path.parent.mkdir(parents=True, exist_ok=True)

    async def go():
        try:
            return await run.main()
        finally:
            await run.close()
    return asyncio.run(go())


def handed_off(result, vendor):
    lines, code = result
    return code == 3 and any(line.startswith(f"challenge: captcha ({vendor})") for line in lines)


def test_an_act_hands_off_a_captcha_frame_page_script_does_not_list(tmp_path, connect):
    fake = connect(FakeChrome())
    assert handed_off(command(tmp_path, "open", PAGE), "challenges.cloudflare.com")
    assert "V" not in fake.attached, "never attach to a captcha frame"


@pytest.mark.parametrize("fake", [FakeChrome(hidden=True), FakeChrome(facts={**SEEN, "bottom": -9935})],
                         ids=["visibility-hidden", "parked-above-the-page"])
def test_an_act_does_not_hand_off_an_unlisted_captcha_frame_nobody_can_see(tmp_path, connect, fake):
    connect(fake)
    lines, code = command(tmp_path, "open", PAGE)
    assert code == 0 and not any(line.startswith("challenge:") for line in lines), lines


@pytest.mark.parametrize("fake", [
    FakeChrome(url=None),
    FakeChrome(listed=[{"src": TURNSTILE, "width": 256, "height": 60, "visible": False, "right": 1270, "bottom": 846}]),
], ids=["no-captcha-frame", "captcha-frame-page-script-lists"])
def test_an_act_reads_no_ax_tree_unless_a_captcha_frame_is_unlisted(tmp_path, connect, fake):
    connect(fake)
    lines, code = command(tmp_path, "open", PAGE)
    assert code == 0, lines
    assert fake.ax_reads() == [] and not [m for _, m, _ in fake.sent if m == "DOM.describeNode"]


def test_snapshot_hands_off_a_captcha_frame_page_script_does_not_list(tmp_path, connect):
    fake = connect(FakeChrome())
    assert handed_off(command(tmp_path, "snapshot"), "challenges.cloudflare.com")
    assert "V" not in fake.attached, "never attach to a captcha frame"


# r1-verifier V1: a captcha frame is told apart by its frame, not by its URL.
class WithHiddenCopy(FakeChrome):
    """Also a hidden copy H of the captcha frame, same URL, out of process; page script lists H (as `listed` gives it)
    and AX leaves it out (visibility:hidden)."""

    async def send(self, method, params=None, **kw):
        r = await super().send(method, params, **kw)
        if method == "Target.getTargets":
            r["targetInfos"].append({"targetId": "H", "type": "iframe", "url": self.url, "parentFrameId": "T"})
        return r


def test_an_act_hands_off_a_shown_captcha_frame_whose_url_a_listed_hidden_copy_shares(tmp_path, connect):
    fake = connect(WithHiddenCopy(listed=[{"src": TURNSTILE, **SEEN, "visible": False}]))
    assert handed_off(command(tmp_path, "open", PAGE), "challenges.cloudflare.com")
    assert not {"V", "H"} & set(fake.attached), "never attach to a captcha frame"


def test_an_act_reads_no_ax_tree_for_a_listed_captcha_frame_whose_url_changed(tmp_path, connect):
    """Page script lists the frame by its src; its document's URL is no longer that (a redirect, an in-frame
    navigation). Hidden, so no hand-off: every act's look would read the AX tree if it were taken for an unlisted one."""
    fake = connect(FakeChrome(listed=[{"src": TURNSTILE, **SEEN, "visible": False}],
                              url=TURNSTILE + "&step=2", hidden=True))
    lines, code = command(tmp_path, "open", PAGE)
    assert code == 0 and fake.ax_reads() == [], (lines, fake.ax_reads())
