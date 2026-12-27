"""Reviewer repro (r3-review, #171): the page being left never calms (its text length changes on every settle poll)
and the back neither commits nor drops (a cross-site iframe's beforeunload longer than the run). Same fake Chrome and
clock as abx/tests/test_back_commit.py; only the SETTLE_JS answer differs."""
import itertools
import sys

from test_back_commit import Chrome, back, L  # noqa: F401  (back is the fixture)
from abx import cli, page


def test_never_calm_page_back_never_commits(back, monkeypatch):
    n = itertools.count(500)

    class NeverCalm(Chrome):
        def value(self, expr):
            if expr == page.SETTLE_JS:
                return [L, next(n), "complete", next(n)]
            return super().value(expr)
    monkeypatch.setattr(sys.modules["test_back_commit"], "Chrome", NeverCalm)
    lines, secs = back()
    print(f"\nRESULT abx={cli.__file__} lines={lines} secs={secs:.2f}")


def test_cycling_page_left_then_back_commits_late(back, monkeypatch):
    """The page being left cycles through two texts (a carousel: settle stops on it with 'cycling'); the page gone back
    to is calm. The back commits 3 s after it starts (V1: a cross-site iframe's slow beforeunload)."""
    flip = itertools.cycle([7, 8])

    class Carousel(Chrome):
        def value(self, expr):
            if expr == page.SETTLE_JS and self.shown[0] == L:
                h = next(flip)
                return [L, 500 + h, "complete", h]
            return super().value(expr)
    monkeypatch.setattr(sys.modules["test_back_commit"], "Chrome", Carousel)
    lines, secs = back(commit_s=3.0)
    print(f"\nRESULT abx={cli.__file__} lines={lines} secs={secs:.2f}")
