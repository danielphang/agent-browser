"""rvf1 verifier: R235-1 says one timed-out call must be judged once. Two parts.
1. Tab.send alone, against a stub CDP: for a call on the page's session and on an out-of-process frame's session,
   and each screenshot outcome (sent, refused, none), the exception type raised and the screenshots sent.
2. Whole commands on the PR's slow fake Chrome: timed-out calls (other than the screenshot) vs screenshots sent, so a
   count of 2 is explained as 2 calls, not 2 judgments of one call.
Run from abx/: uv run pytest -q -s <this file> -p no:cacheprovider --rootdir=."""
import asyncio

import pytest

from abx import cdp as cdp_mod
from abx.cdp import CDPError
from abx.page import Crashed, Loading, Tab
from tests.test_hung_page import hung_page  # noqa: F401 (fixture)
from tests import test_hung_page as hung
from tests.test_slow_page import NEXT, START, SLOW, Tab as SlowTab, fake_chrome, run_abx  # noqa: F401 (fixture)


class StubCDP:
    def __init__(self, shot):
        self.shot, self.sent = shot, []

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        self.sent.append((method, session_id))
        if method != "Page.captureScreenshot":
            raise TimeoutError
        if self.shot == "refused":
            raise CDPError("Page.captureScreenshot: Target crashed")
        if self.shot == "none":
            raise TimeoutError
        return {"data": ""}


@pytest.mark.parametrize("frame", ["page", "oopif"])
@pytest.mark.parametrize("shot", ["sent", "refused", "none"])
def test_tab_send(frame, shot):
    cdp = StubCDP(shot)
    top = Tab(cdp, "T", "S-top")
    tab = top if frame == "page" else Tab(cdp, "F", "S-frame", parent=top, oopif=True)
    try:
        asyncio.run(tab.send("Runtime.evaluate", {}))
        raised = None
    except TimeoutError as e:
        raised = type(e).__name__
    shots = [s for m, s in cdp.sent if m == "Page.captureScreenshot"]
    print(f"\nTab.send frame={frame} screenshot={shot}: raised={raised} screenshots={len(shots)} on={shots}")


@pytest.mark.parametrize("argv,dialog", [(["snapshot"], True), (["open", NEXT], True), (["snapshot"], False)])
def test_calls_vs_shots(fake_chrome, capsys, monkeypatch, argv, dialog):
    timed_out, shots = [], [0]
    real = cdp_mod.CDP.send

    async def send(self, method, params=None, **kw):
        if method == "Page.captureScreenshot" and kw.get("timeout") == 1:
            shots[0] += 1
        try:
            return await real(self, method, params, **kw)
        except TimeoutError:
            if method != "Page.captureScreenshot":
                timed_out.append(method)
            raise

    monkeypatch.setattr(cdp_mod.CDP, "send", send)
    fake_chrome(SlowTab(START, SLOW, commit_s=None, pending=True, dialog=dialog))
    code, out = run_abx(argv, capsys)
    with capsys.disabled():
        print(f"\n{' '.join(argv)} dialog={dialog}: exit={code} timed-out calls={timed_out} judgment screenshots={shots[0]}")
