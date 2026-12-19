"""R235-1 fix wave: Page.captureScreenshot probes per command, on the PR's two fake Chromes. The first three cases are
r1-review/probe_count.py unchanged (test_slow_page.py's Tab); the crashed cases use test_hung_page.py's PageSession.
Run from abx/: uv run pytest -q -s <this file> -p no:cacheprovider --rootdir=."""
import pytest

from tests import test_hung_page as hung
from tests.test_hung_page import hung_page  # noqa: F401 (fixture)
from tests.test_slow_page import NEXT, START, SLOW, Tab, fake_chrome, run_abx  # noqa: F401 (fixture)


class Counting(Tab):
    shots = 0

    def handle(self, ws, msg):
        if msg.get("method") == "Page.captureScreenshot":
            Counting.shots += 1
        return super().handle(ws, msg)


@pytest.mark.parametrize("argv,dialog", [(["snapshot"], True), (["open", NEXT], True), (["snapshot"], False)])
def test_count(fake_chrome, capsys, argv, dialog):
    Counting.shots = 0
    fake_chrome(Counting(START, SLOW, commit_s=None, pending=True, dialog=dialog))
    code, out = run_abx(argv, capsys)
    with capsys.disabled():
        print(f"\nslow fake: {' '.join(argv)} dialog={dialog}: exit={code} line1={out[0]!r} "
              f"screenshot probes={Counting.shots}")


@pytest.mark.parametrize("argv,crashed", [(["snapshot"], True), (["open", hung.URL], True), (["open", hung.URL], False)])
def test_count_hung(hung_page, monkeypatch, capsys, argv, crashed):
    monkeypatch.setattr(hung, "PAGE", hung.PageSession(crashed=crashed))
    code, out = run_abx(argv, capsys)
    with capsys.disabled():
        print(f"\nhung fake: {' '.join(argv)} crashed={crashed}: exit={code} line1={out[0]!r} "
              f"screenshot probes={hung.PAGE.sent.count('Page.captureScreenshot')}")
