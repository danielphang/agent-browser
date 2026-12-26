"""#13 round 2: HTTP status after an act, including Chrome's own error page for an error status with an empty body
(verifier findings V1-V3, evidence/issues/13-retry-after-backoff/r1-verifier/e2e.txt S6/S7, e2e-empty-click.txt S9).
Fakes stand in for Chrome; the real-Chrome proof is r2-coder/e2e*.txt."""
import asyncio
import json

import pytest

from abx import chrome
from abx import cli
from abx.page import Tab

ERROR_PAGE = "chrome-error://chromewebdata/"
HISTORY = {"currentIndex": 1, "entries": [{"id": 1, "url": "http://ok.test/"}, {"id": 2, "url": "http://busy.test/x"}]}


class FakeCDP:
    """Answers the isolated-world eval with `href` and `doc`, and Page.getNavigationHistory with HISTORY."""

    def __init__(self, href, doc=(1.0, 200), nav=None):
        self.href, self.doc, self.nav, self.sent = href, doc, nav or {}, []

    async def send(self, method, params=None, **kw):
        self.sent.append(method)
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "Page.getNavigationHistory":
            return HISTORY
        if method == "Page.navigate":
            return self.nav
        assert method == "Runtime.evaluate", method
        expr = params["expression"]
        value = list(self.doc) if expr == cli.DOC_JS else [self.href, "busy.test"]
        return {"result": {"value": value}}


def test_location_of_chrome_error_page_is_the_url_it_failed_to_load():
    tab = Tab(FakeCDP(ERROR_PAGE), "T", "S")
    assert asyncio.run(tab.location()) == ["http://busy.test/x", "busy.test"]


def test_location_of_a_normal_page_does_not_read_history():
    cdp = FakeCDP("http://ok.test/")
    assert asyncio.run(Tab(cdp, "T", "S").location())[0] == "http://ok.test/"
    assert "Page.getNavigationHistory" not in cdp.sent


def run_in(tmp_path, argv, cdp):
    run = cli.Run(cli.parser().parse_args(argv), {"ABX_HOME": str(tmp_path)})
    run.cdp, run.tab = cdp, Tab(cdp, "T", "S")
    return run


def test_empty_body_429_on_error_page_holds_the_site_not_chromewebdata(tmp_path):
    """V2: the hold goes to the domain the browser tried to load."""
    run = run_in(tmp_path, ["snapshot"], FakeCDP(ERROR_PAGE, doc=(2.0, 429)))
    run.url = asyncio.run(run.tab.location())[0]
    asyncio.run(run.check_status(1.0))
    st = json.loads((tmp_path / "pacing.json").read_text())
    assert st["backoff"] == {"busy.test": 1}
    assert run.status == 429
    assert any(l.startswith("backoff: HTTP 429 from busy.test") for l in run.lines)


def test_429_after_unreadable_url_holds_the_site_not_empty(tmp_path):
    """RV1 (r1-review/empty-url-repro.txt): act() leaves url '' when location() stays unreadable for 5 s, but the
    status read can still succeed; the hold must go to the page's domain, not '' (and, since R2-1, to the act's)."""
    run = run_in(tmp_path, ["snapshot"], FakeCDP("http://busy.test/x", doc=(2.0, 429)))
    run.url, run.domain = "", "ok.test"
    asyncio.run(run.check_status(1.0))
    st = json.loads((tmp_path / "pacing.json").read_text())
    assert st["backoff"] == {"busy.test": 1, "ok.test": 1}
    assert any(l.startswith("backoff: HTTP 429 from busy.test") for l in run.lines)


def test_429_with_url_still_unreadable_holds_the_act_domain(tmp_path):
    """RV1: if the url still cannot be read, the hold falls back to the domain the act paced, not ''."""
    run = run_in(tmp_path, ["snapshot"], FakeCDP("", doc=(2.0, 429)))
    run.url, run.domain = "", "ok.test"
    asyncio.run(run.check_status(1.0))
    assert json.loads((tmp_path / "pacing.json").read_text())["backoff"] == {"ok.test": 1}


def test_429_after_a_redirect_holds_the_act_domain_and_the_landed_one(tmp_path):
    """R2-1 (r2-review/redirect-hold-repro.txt): `open a.test` redirected to b.test, which answered 429. Retrying the
    same url paces a.test, so it must be held too, or the redirect reaches the 429 server early (TELLS D12)."""
    run = run_in(tmp_path, ["snapshot"], FakeCDP("http://b.test/x", doc=(2.0, 429)))
    run.url, run.domain = "http://b.test/x", "a.test"
    asyncio.run(run.check_status(1.0))
    st = json.loads((tmp_path / "pacing.json").read_text())
    assert st["backoff"] == {"a.test": 1, "b.test": 1}
    assert min(st["next"]["a.test"], st["next"]["b.test"]) - run.pacer.clock() >= 119


def test_same_document_is_not_a_new_status(tmp_path):
    run = run_in(tmp_path, ["snapshot"], FakeCDP("http://busy.test/x", doc=(1.0, 429)))
    run.url = "http://busy.test/x"
    asyncio.run(run.check_status(1.0))
    assert run.status is None and not (tmp_path / "pacing.json").exists()


def test_other_error_status_is_reported(tmp_path):
    """An empty-body 404 no longer fails `open` (V1), so the status is printed instead."""
    run = run_in(tmp_path, ["snapshot"], FakeCDP(ERROR_PAGE, doc=(2.0, 404)))
    run.url = asyncio.run(run.tab.location())[0]
    asyncio.run(run.check_status(1.0))
    assert run.status == 404 and "HTTP 404" in run.lines


def test_open_treats_error_status_page_as_loaded(tmp_path, monkeypatch):
    """V1: Page.navigate's net::ERR_HTTP_RESPONSE_CODE_FAILURE means Chrome committed its own error page for an
    error status; `open` goes on to the status check instead of failing."""
    cdp = FakeCDP(ERROR_PAGE, nav={"frameId": "T", "errorText": "net::ERR_HTTP_RESPONSE_CODE_FAILURE"})
    run = run_in(tmp_path, ["open", "http://busy.test/x"], cdp)
    seen = []

    async def act(kind, fn, domain=None):
        await fn()
        seen.append(domain)

    async def settle(**kw):
        pass

    monkeypatch.setattr(run, "act", act)
    monkeypatch.setattr(run, "settle", settle)
    asyncio.run(run.cmd_open())
    assert seen == ["busy.test"]


def test_open_still_fails_on_a_network_error(tmp_path, monkeypatch):
    run = run_in(tmp_path, ["open", "http://nx.test/"], FakeCDP(ERROR_PAGE, nav={"errorText": "net::ERR_NAME_NOT_RESOLVED"}))

    async def act(kind, fn, domain=None):
        await fn()

    monkeypatch.setattr(run, "act", act)
    try:
        asyncio.run(run.cmd_open())
    except cli.Fail as e:
        assert "ERR_NAME_NOT_RESOLVED" in str(e)
    else:
        raise AssertionError("open did not fail")


class LoadFailedCDP(FakeCDP):
    """Chrome's error page for a load that got no HTTP response (status 0); its error code is `code`."""

    def __init__(self, href, code):
        super().__init__(href, doc=(2.0, 0))
        self.code = code

    async def send(self, method, params=None, **kw):
        if method == "Runtime.evaluate" and params["expression"] == cli.LOAD_ERROR_JS:
            self.sent.append(method)
            return {"result": {"value": self.code}}
        return await super().send(method, params, **kw)


def test_network_failure_reports_load_failed(tmp_path):
    """R2V1 (r2-verifier/e2e-r2.txt N2): a click onto a refused/unsafe port landed on Chrome's error page with no
    HTTP status; the url line shows the URL it tried, so a separate line must say the load failed."""
    run = run_in(tmp_path, ["snapshot"], LoadFailedCDP(ERROR_PAGE, "ERR_UNSAFE_PORT"))
    run.url = asyncio.run(run.tab.location())[0]
    asyncio.run(run.check_status(1.0))
    assert run.status == 0
    assert "load failed: ERR_UNSAFE_PORT" in run.lines
    assert not (tmp_path / "pacing.json").exists() or "busy.test" not in json.loads(
        (tmp_path / "pacing.json").read_text()).get("backoff", {})


def test_status_0_on_a_normal_page_prints_nothing(tmp_path):
    """file:, data:, about: documents have no HTTP status either; only Chrome's error page is a failure."""
    run = run_in(tmp_path, ["snapshot"], LoadFailedCDP("file:///tmp/x.html", False))
    run.url = "file:///tmp/x.html"
    asyncio.run(run.check_status(1.0))
    assert run.status == 0 and run.lines == []


class ActCDP(FakeCDP):
    """Enough of Chrome for Run.act on one tab at `href`, with no challenge on the page."""

    async def send(self, method, params=None, **kw):
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.href}]}
        if method in ("Emulation.setFocusEmulationEnabled", "Page.enable"):
            return {}
        if method == "Runtime.evaluate" and params["expression"].startswith("[document.title"):
            return {"result": {"value": ["Title", []]}}
        return await super().send(method, params, **kw)


@pytest.mark.parametrize("kind,domain,start,left", [
    ("open", "twitter.test", 200, {}), ("act", None, 200, {}),
    ("open", "twitter.test", 429, {}), ("act", None, 429, {"twitter.test": 1}),
], ids=["open-redirects", "click-lands-elsewhere", "open-from-its-429-page-redirects", "act-from-its-429-page"])
def test_a_200_ends_the_streak_of_each_domain_that_answered(tmp_path, monkeypatch, kind, domain, start, left):
    """#175 V1 (r1-verifier/redirect-main.txt vs redirect-branch.txt): `open http://twitter.test/` redirects to x.test,
    which answers 200; twitter.test answered too, with the redirect, so its streak ends, even when the open left
    twitter.test's own 429 page. V2 (r2-verifier/newtab-main.txt vs newtab-branch.txt): a click on twitter.test's
    normal page that lands on x.test may have gone through twitter.test, as a 429 there would have assumed, so its
    streak ends too. A `back` or click from twitter.test's own 429 page got no answer from it, so its streak goes on."""
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    (tmp_path / "pacing.json").write_text(json.dumps({"backoff": {"twitter.test": 1, "x.test": 1}}))
    cdp = ActCDP("http://twitter.test/", (1.0, start))
    run = run_in(tmp_path, ["snapshot"], cdp)
    run.state = {}

    async def go():
        cdp.href, cdp.doc = "http://x.test/", (2.0, 200)
    asyncio.run(run.act(kind, go, domain))
    assert run.status == 200
    assert json.loads((tmp_path / "pacing.json").read_text())["backoff"] == left


def test_an_act_from_its_503_page_keeps_the_streak(tmp_path, monkeypatch):
    """#382: a click on twitter.test's 503 page that lands on x.test asked twitter.test nothing, as one on its 429 page
    did, so twitter.test's streak goes on. Ending it would shorten its next hold (TELLS D12)."""
    test_a_200_ends_the_streak_of_each_domain_that_answered(tmp_path, monkeypatch, "act", None, 503,
                                                            {"twitter.test": 1})


class HostlessCDP(ActCDP):
    """Chrome's reads on a page with no host (c2-coder/probe-status0.txt): it is not Chrome's error page, and its
    navigation entry has a transferSize. about:blank reads status 0 and transferSize 0, a file:// page 200 and its
    size."""

    def __init__(self, href, doc, transfer):
        super().__init__(href, doc)
        self.transfer = transfer

    async def send(self, method, params=None, **kw):
        expr = (params or {}).get("expression")
        if expr == cli.LOAD_ERROR_JS:
            return {"result": {"value": False}}
        if expr == cli.TRANSFER_JS:
            return {"result": {"value": self.transfer}}
        return await super().send(method, params, **kw)


@pytest.mark.parametrize("landing,doc,transfer", [
    ("about:blank", (2.0, 0), 0), ("file:///tmp/x.html", (2.0, 200), 334),
], ids=["about-blank", "file"])
def test_a_page_with_no_host_ends_no_streak(tmp_path, monkeypatch, landing, doc, transfer):
    """#175 RW1 (r2-review/hostless-back-branch.txt): a click on twitter.test's 429 page, such as its own Back button,
    lands on a page with no host. No site sent that page, so twitter.test's streak goes on and its next 429 waits twice
    as long."""
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    (tmp_path / "pacing.json").write_text(json.dumps({"backoff": {"twitter.test": 1}}))
    cdp = HostlessCDP("http://twitter.test/", (1.0, 429), transfer)
    run = run_in(tmp_path, ["snapshot"], cdp)
    run.state = {}

    async def go():
        cdp.href, cdp.doc = landing, doc
    asyncio.run(run.act("act", go))
    assert run.status == doc[1] and not any(l.startswith(("backoff:", "load failed")) for l in run.lines)
    assert json.loads((tmp_path / "pacing.json").read_text())["backoff"] == {"twitter.test": 1}


class EntryCDP(FakeCDP):
    """#285: also answers a read of the navigation entry's transferSize: 0 when Chrome took the document from its cache
    and sent nothing (evidence/issues/285-cached-entry-pacing/r1-coder/repro/entries.txt). And a read of the document's
    own age, performance.now(): ms since its navigation began, on its renderer's monotonic clock
    (rf1-coder/repro/age.txt)."""

    def __init__(self, href, doc, transfer, age=0):
        super().__init__(href, doc=doc)
        self.transfer = transfer
        self.age = age

    async def send(self, method, params=None, **kw):
        expr = (params or {}).get("expression", "")
        if method == "Runtime.evaluate" and "performance.now()" in expr:
            self.sent.append(method)
            return {"result": {"value": self.age}}
        if method == "Runtime.evaluate" and expr != cli.DOC_JS and "transferSize" in expr:
            self.sent.append(method)
            return {"result": {"value": self.transfer}}
        return await super().send(method, params, **kw)


def held_once(tmp_path):
    """pacing.json after one 429 from busy.test: held (its next slot far ahead), streak 1."""
    st = {"next": {"busy.test": 4e9}, "backoff": {"busy.test": 1}}
    (tmp_path / "pacing.json").write_text(json.dumps(st))
    return st


def test_back_to_a_429_page_chrome_took_from_its_cache_changes_no_hold(tmp_path):
    """#285: `back` to a 429 page with no cache header is shown from Chrome's cache (entry type back_forward,
    transferSize 0, no request: repro/entries.txt A). The site was not asked, so its hold and streak stay as they were,
    and no `backoff:` line says it answered again."""
    before = held_once(tmp_path)
    run = run_in(tmp_path, ["back"], EntryCDP("http://busy.test/x", doc=(2.0, 429), transfer=0))
    run.url, run.domain = "http://busy.test/x", "busy.test"
    asyncio.run(run.check_status(1.0))
    st = json.loads((tmp_path / "pacing.json").read_text())
    assert (st["next"], st["backoff"]) == (before["next"], before["backoff"])
    assert run.status == 429
    assert run.lines == ["HTTP 429 (from Chrome's cache; nothing was sent)"]


def test_back_to_a_429_page_fetched_again_doubles_the_streak(tmp_path):
    """#285: a no-store 429 page is fetched again on `back` (transferSize 324, one request: repro/entries.txt B): the
    site did answer 429 again."""
    held_once(tmp_path)
    run = run_in(tmp_path, ["back"], EntryCDP("http://busy.test/x", doc=(2.0, 429), transfer=324))
    run.url, run.domain = "http://busy.test/x", "busy.test"
    asyncio.run(run.check_status(1.0))
    assert json.loads((tmp_path / "pacing.json").read_text())["backoff"] == {"busy.test": 2}
    assert any(l.startswith("backoff: HTTP 429 from busy.test") for l in run.lines)


@pytest.mark.parametrize("argv", [["back"], ["click", "e1"]])
def test_a_page_restored_from_the_back_forward_cache_keeps_the_streak(tmp_path, argv):
    """#285: going back from a 429 page to the 200 page before it, by `back` or by the page's own Back button
    (history.back()), restores that page from Chrome's back/forward cache: the same document as before, older than the
    one the act left, with its first load's `navigate` entry (status 200, transferSize 324) and no request
    (repro/entries.txt C, D). The site sent no 200, so the streak stays and the next 429 waits twice as long."""
    before = held_once(tmp_path)
    run = run_in(tmp_path, argv, EntryCDP("http://busy.test/list", doc=(0.5, 200), transfer=324, age=60_000))
    run.url, run.domain = "http://busy.test/list", "busy.test"
    asyncio.run(run.check_status(1.0))
    st = json.loads((tmp_path / "pacing.json").read_text())
    assert (st["next"], st["backoff"]) == (before["next"], before["backoff"])
    assert run.status == 200 and run.lines == []


def test_a_429_fetched_into_a_renderer_whose_clock_lags_still_holds_the_site(tmp_path):
    """V285-1: each renderer process fixes its wall-clock offset once, so the performance.timeOrigin values of two
    processes disagree by however far the wall clock moved against the monotonic clock between their starts (NTP slew,
    or a machine sleep: evidence/issues/285-cached-entry-pacing/rf1-coder/repro/skew-short.txt). A 429 fetched into an
    older process can then read older than the page the act left. On its own clock it began during the act (age 0), so
    the site did answer 429 and is held again."""
    held_once(tmp_path)
    run = run_in(tmp_path, ["click", "e1"], EntryCDP("http://busy.test/x", doc=(1.0, 429), transfer=324, age=0))
    run.url, run.domain = "http://busy.test/x", "busy.test"
    asyncio.run(run.check_status(2.0))
    assert json.loads((tmp_path / "pacing.json").read_text())["backoff"] == {"busy.test": 2}
    assert any(l.startswith("backoff: HTTP 429 from busy.test") for l in run.lines)
