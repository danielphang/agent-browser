"""#176 reproduction: `abx open <url>` through the parser and Run.cmd_open with a fake Chrome. The tab is on
held.test, which a 429 left held for 140 s. Prints how the open was paced (or the usage error) for each URL.
Run from a checkout: uv run --project abx python <this file>"""
import asyncio
import contextlib
import io
import json
import tempfile
import time
from pathlib import Path

from abx import chrome, cli
from abx.cdp import CDPError
from abx.page import Tab


class FakeChrome:
    """The tab sits on https://held.test/. Page.navigate refuses a URL with no scheme, as real Chrome does
    (evidence/03-verify-r1/adv-error-paths.txt: `abx open notaurl` -> CDPError: Page.navigate: Cannot navigate to
    invalid URL); anything else loads."""

    def __init__(self):
        self.href, self.doc, self.sent = "https://held.test/", 1.0, []

    async def send(self, method, params=None, **kw):
        self.sent.append(method)
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.href}]}
        if method in ("Emulation.setFocusEmulationEnabled", "Page.enable"):
            return {}
        if method == "Page.navigate":
            if "://" not in params["url"]:
                raise CDPError("Page.navigate: Cannot navigate to invalid URL")
            self.href, self.doc = params["url"], 2.0
            return {"frameId": "T"}
        expr = params["expression"]
        if expr == cli.DOC_JS:
            return {"result": {"value": [self.doc, 200]}}
        if expr == "[location.href, document.title]":
            return {"result": {"value": [self.href, "Title"]}}
        return {"result": {"value": ["Title", []]}}


def open_once(url):
    home = Path(tempfile.mkdtemp())
    (home / "pacing.json").write_text(json.dumps({"next": {"held.test": time.time() + 140}, "backoff": {"held.test": 1}}))
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            args = cli.parser().parse_args(["open", url])
    except SystemExit as e:
        return f"exit {e.code} at parse time, Chrome untouched; stderr: {err.getvalue().strip().splitlines()[-1]}"
    chrome.frontmost, chrome.restore_front = (lambda: (1, "term")), (lambda before, port: None)
    run = cli.Run(args, {"ABX_HOME": str(home)})
    fake = FakeChrome()
    run.cdp, run.tab = fake, Tab(fake, "T", "S")
    slept = []
    run.pacer.sleep = lambda s: slept.append(round(s))

    async def settle(**kw):
        pass
    run.settle = settle
    try:
        asyncio.run(run.cmd_open())
        outcome = "ok"
    except Exception as e:
        outcome = f"{type(e).__name__}: {e}"
    hist = {d: len(v) for d, v in json.loads((home / "pacing.json").read_text()).get("hist", {}).items()}
    return f"paced on {run.domain!r}, slept {slept}s, then {outcome}; hist={hist}; Page.navigate sent: {'Page.navigate' in fake.sent}"


for u in ["example.com", "www.example.com", "localhost:8000", "127.0.0.1:8000/x", "https://b.test/"]:
    print(f"abx open {u}\n  -> {open_once(u)}")
