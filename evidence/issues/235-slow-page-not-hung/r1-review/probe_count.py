"""R235 review: how many Page.captureScreenshot probes one timed-out call costs, per command, on the PR's fake Chrome
(abx/tests/test_slow_page.py). Run: cd abx && uv run pytest -q -s <this file> -p no:cacheprovider --rootdir=."""
import pytest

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
        print(f"\n{' '.join(argv)} dialog={dialog}: exit={code} line1={out[0]!r} screenshot probes={Counting.shots}")
