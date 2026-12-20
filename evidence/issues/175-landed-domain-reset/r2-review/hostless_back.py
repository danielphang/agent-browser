"""r2-review RW1 reproduction: `abx back` from b.test's 429 page to a page with no hostname (about:blank, file://)
that reports HTTP status 0. Drives cli.Run.act through a fake CDP, as abx/tests/test_status.py does.
Usage: uv run --project <abx dir> python hostless_back.py   (prints the persisted backoff streaks after each case)"""
import asyncio
import inspect
import json
import sys
import tempfile
from pathlib import Path

from abx import chrome, cli, pace
from abx.page import Tab


class CDP:
    def __init__(self, href, doc):
        self.href, self.doc = href, doc

    async def send(self, method, params=None, **kw):
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.href}]}
        if method in ("Emulation.setFocusEmulationEnabled", "Page.enable"):
            return {}
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        assert method == "Runtime.evaluate", method
        expr = params["expression"]
        if expr == cli.DOC_JS:
            return {"result": {"value": list(self.doc)}}
        if expr == cli.LOAD_ERROR_JS:
            return {"result": {"value": ""}}  # not Chrome's error page
        if expr.startswith("[document.title"):
            return {"result": {"value": ["Title", []]}}
        return {"result": {"value": [self.href, "Title"]}}  # location()


def case(landing_url, start_status):
    home = Path(tempfile.mkdtemp())
    (home / "pacing.json").write_text(json.dumps({"backoff": {"b.test": 1}}))
    cdp = CDP("http://b.test/", (1.0, start_status))
    run = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(home)})
    run.cdp, run.tab, run.state = cdp, Tab(cdp, "T", "S"), {}

    async def go():  # `abx back` lands on the previous history entry
        cdp.href, cdp.doc = landing_url, (2.0, 0)
    asyncio.run(run.act("act", go))
    left = json.loads((home / "pacing.json").read_text())["backoff"]
    print(f"back from b.test page (start status {start_status}) to {landing_url!r} (status 0): backoff={left}")


chrome.frontmost = lambda: (1, "com.example.terminal")
chrome.restore_front = lambda before, port: None
print("abx from", Path(cli.__file__).resolve().parent)
print("Pacer.response", inspect.signature(pace.Pacer.response))
for url in ("about:blank", "file:///tmp/x.html", "chrome://newtab/"):
    case(url, 429)
sys.exit(0)
