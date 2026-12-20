"""#176: `abx open` takes only a URL it can pace on that URL's own site. A bare host has no domain, so the open was
paced, capped and held on the site the tab was on, then Chrome refused it
(evidence/issues/176-open-needs-scheme/r1-coder/repro-main.txt). Fakes stand in for Chrome."""
import asyncio
import json
import time

import pytest

from abx import chrome, cli
from abx.page import Tab


@pytest.mark.parametrize("url", ["example.com", "www.example.com", "localhost:8000", "127.0.0.1:8000/x"])
def test_url_without_a_scheme_is_a_usage_error_before_chrome_is_touched(url, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli.sys, "platform", "darwin")
    monkeypatch.setenv("ABX_HOME", str(tmp_path))
    monkeypatch.setattr(chrome, "ensure", lambda *a: pytest.fail("Chrome touched on a usage error"))
    with pytest.raises(SystemExit) as e:
        cli.main(["open", url])
    out = capsys.readouterr()
    assert e.value.code == 2
    assert "https://" in out.err
    assert out.out == ""


@pytest.mark.parametrize("url", ["https://b.test/", "http://127.0.0.1:8771/index.html?tag=it", "http://[::1]:8771/cap1",
                                 "HTTPS://Example.com/Path"])
def test_full_url_reaches_open_unchanged(url):
    assert cli.parser().parse_args(["open", url]).url == url


class FakeCDP:
    """The tab is on `href`; Page.navigate loads the URL it is given."""

    def __init__(self, href):
        self.href, self.doc = href, 1.0

    async def send(self, method, params=None, **kw):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.href}]}
        if method in ("Emulation.setFocusEmulationEnabled", "Page.enable"):
            return {}
        if method == "Page.getNavigationHistory":
            return {"currentIndex": 0, "entries": [{"id": 1, "url": self.href}]}
        if method == "Page.navigate":
            self.href, self.doc = params["url"], 2.0
            return {"frameId": "T"}
        assert method == "Runtime.evaluate", method
        expr = params["expression"]
        if expr == cli.DOC_JS:
            return {"result": {"value": [self.doc, 200]}}
        if expr == "[location.href, document.title]":
            return {"result": {"value": [self.href, "Title"]}}
        return {"result": {"value": ["Title", []]}}


def test_open_on_another_site_does_not_wait_out_the_current_sites_hold(tmp_path, monkeypatch):
    held_until = time.time() + 1800
    (tmp_path / "pacing.json").write_text(json.dumps({"next": {"a.test": held_until}, "backoff": {"a.test": 1}}))
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    run = cli.Run(cli.parser().parse_args(["open", "https://b.test/"]), {"ABX_HOME": str(tmp_path)})
    cdp = FakeCDP("https://a.test/")
    run.cdp, run.tab = cdp, Tab(cdp, "T", "S")
    slept = []
    run.pacer.sleep = slept.append

    async def settle(**kw):
        pass
    run.settle = settle
    asyncio.run(run.cmd_open())
    st = json.loads((tmp_path / "pacing.json").read_text())
    assert slept == []
    assert list(st["hist"]) == ["b.test"]
    assert st["next"]["a.test"] == held_until


@pytest.mark.parametrize("url", ["about:blank", "file:///tmp/page.html", "data:text/html,<p>hi</p>"])
def test_url_on_no_site_opens_without_waiting_out_or_touching_the_current_sites_hold(url, tmp_path, monkeypatch):
    held_until = time.time() + 1800
    (tmp_path / "pacing.json").write_text(json.dumps({"next": {"a.test": held_until}, "backoff": {"a.test": 1}}))
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    run = cli.Run(cli.parser().parse_args(["open", url]), {"ABX_HOME": str(tmp_path)})
    cdp = FakeCDP("https://a.test/")
    run.cdp, run.tab = cdp, Tab(cdp, "T", "S")
    slept = []
    run.pacer.sleep = slept.append

    async def settle(**kw):
        pass
    run.settle = settle
    asyncio.run(run.cmd_open())
    st = json.loads((tmp_path / "pacing.json").read_text())
    assert run.url == url
    assert slept == []
    assert "a.test" not in st.get("hist", {})
    assert st["next"]["a.test"] == held_until
