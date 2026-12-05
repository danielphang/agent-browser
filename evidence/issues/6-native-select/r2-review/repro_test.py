"""Reviewer r2 reproductions for #6 at HEAD (not part of the suite): the 'could not select' message, cli.py:432."""
import sys
sys.path.insert(0, "tests")
from test_select import FakeTab, run_select


class SwallowingTab(FakeTab):
    """A <select> whose keydown handler calls preventDefault: type-ahead never moves the selection."""

    async def send(self, method, params=None, **kw):
        self.log.append((method, params))
        if params.get("text"):
            self.typed += params["text"]


def test_nothing_selected_names_last_option(monkeypatch):
    tab = SwallowingTab(["Small", "Medium", "Large"], selected=-1)  # a framework set selectedIndex = -1
    lines, err = run_select(monkeypatch, tab, "Medium")
    print("err:", repr(err))
    assert err is not None and "Large" not in str(err), "the error names the last option, which is not selected"
