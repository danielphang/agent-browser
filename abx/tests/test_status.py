"""#13 round 2: HTTP status after an act, including Chrome's own error page for an error status with an empty body
(verifier findings V1-V3, evidence/issues/13-retry-after-backoff/r1-verifier/e2e.txt S6/S7, e2e-empty-click.txt S9).
Fakes stand in for Chrome; the real-Chrome proof is r2-coder/e2e*.txt."""
import asyncio
import json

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
    assert st["backoff"] == {"busy.test": 1}  # #78: only the landed site counts a streak; the act's is held, below
    assert st["next"]["ok.test"] >= st["next"]["busy.test"]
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
    assert st["backoff"] == {"b.test": 1}  # #78: a.test did not answer 429, so it gets no streak of its own
    assert min(st["next"]["a.test"], st["next"]["b.test"]) - run.pacer.clock() >= 119


def test_cross_site_clicks_onto_429s_do_not_escalate_the_source_site(tmp_path):
    """#78 / R3-1 (evidence/issues/13-retry-after-backoff/r3-review/click-holds-origin-repro.txt): two clicks from
    search.test land on busy0.test and busy1.test, both 429. search.test never answered 429: it gets no streak and is
    held no longer than the site it led to, and the line prints the landed site's own (first-429) wait."""
    for i in range(2):
        run = run_in(tmp_path, ["snapshot"], FakeCDP(f"http://busy{i}.test/x", doc=(2.0 + i, 429)))
        run.url, run.domain = f"http://busy{i}.test/x", "search.test"
        asyncio.run(run.check_status(1.0))
        st = json.loads((tmp_path / "pacing.json").read_text())
        landed = st["next"][f"busy{i}.test"] - run.pacer.clock()
        assert "search.test" not in st["backoff"]
        assert st["next"]["search.test"] - run.pacer.clock() <= max(landed, 144)
        assert 120 <= landed <= 144, f"busy{i}.test is on its first 429"
        assert run.lines == [f"backoff: HTTP 429 from busy{i}.test; the next act there waits {landed:.0f}s"]
    assert st["backoff"] == {"busy0.test": 1, "busy1.test": 1}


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


def test_open_redirected_to_a_new_429_host_each_time_escalates_the_opened_site(tmp_path):
    """#78 r1-verifier V1 (evidence/issues/78-cross-site-429-hold/r1-verifier/main-vs-branch-edge.txt, E3): `open` asks
    a.test itself, which redirects to cdn0, then cdn1, each answering 429. a.test keeps its own streak, so the second
    try holds it about twice as long as the first, and the line prints that longer wait."""
    waits = []
    for i in range(2):
        run = run_in(tmp_path, ["open", "http://a.test/"], FakeCDP(f"http://cdn{i}.test/x", doc=(2.0 + i, 429)))
        run.url, run.domain = f"http://cdn{i}.test/x", "a.test"
        asyncio.run(run.check_status(1.0))
        st = json.loads((tmp_path / "pacing.json").read_text())
        waits.append(st["next"]["a.test"] - run.pacer.clock())
        assert run.lines == [f"backoff: HTTP 429 from cdn{i}.test; the next act there waits {waits[-1]:.0f}s"]
    assert st["backoff"] == {"a.test": 2, "cdn0.test": 1, "cdn1.test": 1}
    assert 120 <= waits[0] <= 144 and 240 <= waits[1] <= 288
