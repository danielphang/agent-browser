def test_default_limit_sleeps_a_wait_just_under_it_and_refuses_one_just_over(held_site, monkeypatch, capsys):
    """REVIEW PROBE (r2-review, not in the PR): with ABX_MAX_WAIT unset, a 530 s hold is slept and a 560 s hold is
    refused, so the default sits under the 600 s tool timeout and above every ordinary gap."""
    set_hold, sent = held_site
    slept = []
    monkeypatch.setattr(pace, "Pacer", functools.partial(pace.Pacer, sleep=slept.append))
    set_hold(530)
    run_abx(["open", "https://example.com/"], capsys)
    assert len(slept) == 1 and 520 < slept[0] <= 530, slept
    set_hold(560)
    code, out = run_abx(["open", "https://example.com/"], capsys)
    assert code == 1 and out[0].startswith("error: paced: next act on example.com allowed in 5"), out
