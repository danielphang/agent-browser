# rvf1 verifier lever: the committed #345 tests, N times each, plus the trailing pause each run had.
import json, os
import pytest
import test_type as t

N = int(os.environ.get("RVF1_N", "300"))
OUT = os.environ["RVF1_OUT"]


@pytest.mark.parametrize("i", range(N))
@pytest.mark.parametrize("after_ms", [1250, 1500])
def test_new(monkeypatch, tmp_path, after_ms, i):
    t.test_settle_waits_for_suggestions_shown_up_to_1_5_s_after_the_last_key(monkeypatch, tmp_path, after_ms)


@pytest.mark.parametrize("i", range(N))
def test_old900(monkeypatch, tmp_path, i):
    t.test_settle_reads_the_page_after_the_last_key_until_it_shows_the_suggestions(monkeypatch, tmp_path)


@pytest.mark.parametrize("i", range(N))
def test_pause_sample(monkeypatch, tmp_path, i):
    """Not a check: records where settle's polls land relative to the last key, to explain the miss rate."""
    cdp = t.SuggestCDP()
    t.run_type_settling(monkeypatch, tmp_path, cdp, "San F", "--settle")
    with open(OUT, "a") as f:
        f.write(json.dumps([round(p - cdp.keyed[-1][0]) for p in cdp.polls]) + "\n")
