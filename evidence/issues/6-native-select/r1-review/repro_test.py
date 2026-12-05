"""Reviewer reproductions for #6 (not part of the suite)."""
import sys
sys.path.insert(0, "tests")
from test_select import FakeTab, ChromeTab, run_select, clicks, key_downs


def test_non_ascii_first_char_clicks_before_refusing(monkeypatch):
    tab = FakeTab(["Choose", "Åland", "Austria"])
    lines, err = run_select(monkeypatch, tab, "Åland")
    print("err:", err, "| clicks:", len(clicks(tab)), "| keydowns:", len(key_downs(tab)), "| open:", tab.open)
    assert err is not None
    assert len(clicks(tab)) == 0, f"{len(clicks(tab))} clicks sent before refusing an option abx can never type"


def test_empty_placeholder_option_clicks_before_refusing(monkeypatch):
    tab = FakeTab(["", "Small", "Large"], selected=1)
    lines, err = run_select(monkeypatch, tab, "")
    print("err:", err, "| clicks:", len(clicks(tab)), "| keydowns:", len(key_downs(tab)))
    assert len(clicks(tab)) == 0


def test_nothing_selected_error_names_last_option(monkeypatch):
    tab = FakeTab(["Åland", "Austria", "Ödland"], selected=-1)  # e.g. a framework set selectedIndex = -1
    lines, err = run_select(monkeypatch, tab, "Åland")
    print("err:", err)
    assert "Ödland" not in str(err), "selectedIndex -1 is read as options[-1]"
