import sys
sys.path.insert(0, "tests")
from test_select import FakeTab, run_select, clicks, key_downs

def test_whitespace_only_label_refused_before_input(monkeypatch):
    tab = FakeTab(["  ", "Small"], selected=1)
    lines, err = run_select(monkeypatch, tab, "")
    print("ws-only:", err, len(clicks(tab)), len(key_downs(tab)))
    assert err is not None and clicks(tab) == [] and key_downs(tab) == []

def test_already_selected_nonascii_succeeds_without_input(monkeypatch):
    tab = FakeTab(["Åland", "Austria"], selected=0)
    lines, err = run_select(monkeypatch, tab, "Åland")
    print("already-selected:", lines, err, len(clicks(tab)), len(key_downs(tab)))
    assert err is None and clicks(tab) == [] and key_downs(tab) == []

def test_ascii_prefix_then_nonascii_still_types(monkeypatch):
    tab = FakeTab(["Choose", "Zürich", "Bern"], selected=0)
    lines, err = run_select(monkeypatch, tab, "Zürich")
    print("ascii-prefix:", lines, err, len(clicks(tab)), len(key_downs(tab)))
    assert err is None and len(clicks(tab)) >= 1 and len(key_downs(tab)) >= 1
