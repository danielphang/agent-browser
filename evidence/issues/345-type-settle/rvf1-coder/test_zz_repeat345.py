import pytest
from test_type import test_settle_waits_for_suggestions_shown_up_to_1_5_s_after_the_last_key as late
from test_type import test_settle_reads_the_page_after_the_last_key_until_it_shows_the_suggestions as at_900


@pytest.mark.parametrize("i", range(500))
@pytest.mark.parametrize("after_ms", [1250, 1500])
def test_late(monkeypatch, tmp_path, after_ms, i):
    late(monkeypatch, tmp_path, after_ms)


@pytest.mark.parametrize("i", range(500))
def test_at_900(monkeypatch, tmp_path, i):
    at_900(monkeypatch, tmp_path)
