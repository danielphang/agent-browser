import pytest
from test_type import SuggestCDP, run_type_settling


@pytest.mark.parametrize("after_ms", [900, 1250])
def test_list_shown_after_the_last_key_is_waited_for(monkeypatch, tmp_path, after_ms):
    class Late(SuggestCDP):
        def shown_at(self):
            return self.keyed[-1][0] + after_ms
    cdp = Late()
    run_type_settling(monkeypatch, tmp_path, cdp, "San F", "--settle")
    assert cdp.polls[-1] >= cdp.shown_at(), ([round(p - cdp.keyed[-1][0]) for p in cdp.polls], after_ms)
