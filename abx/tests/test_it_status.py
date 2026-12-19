"""Issue #81: the integration harness (stealth-check/t_abx.py) reports focus checks it could not exercise on a
locked screen as NOT-EXERCISED - never a pass, and not by itself a reason to exit 1."""
import importlib.util
import sys
from pathlib import Path

import pytest

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"
LOCKED = "com.apple.loginwindow"
FOCUS = "focus: no focus steal during commands (lsappinfo)"
FRONTMOST = "launch: frontmost app restored after launch"
OTHER = "click: >=10 mousemoves before the click"


@pytest.fixture
def t(tmp_path, monkeypatch):
    """A fresh copy of the harness module: no CLI args from pytest, scratch dirs under tmp_path."""
    monkeypatch.setattr(sys, "argv", [str(HARNESS)])
    monkeypatch.setenv("ABX_IT_BASE", str(tmp_path))
    spec = importlib.util.spec_from_file_location("t_abx_under_test", HARNESS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def statuses(t):
    return [st for st, *_ in t.RESULTS]


@pytest.mark.parametrize("name", [FOCUS, FRONTMOST])
@pytest.mark.parametrize("measured", [True, False])
def test_locked_focus_check_is_not_exercised(t, name, measured, capsys):
    t.PRE_FRONT["bundle"] = LOCKED
    assert t.check(name, measured, "d") is False  # never a pass
    assert statuses(t) == ["NOT-EXERCISED"]
    assert capsys.readouterr().out.startswith(f"NOT-EXERCISED {name} — ")


def test_locked_screen_does_not_hide_a_real_failure(t):
    t.PRE_FRONT["bundle"] = LOCKED
    t.check(OTHER, False)
    t.check(OTHER, True)
    assert statuses(t) == ["FAIL", "PASS"]


@pytest.mark.parametrize("measured, status", [(True, "PASS"), (False, "FAIL")])
def test_unlocked_focus_check_unchanged(t, measured, status):
    t.PRE_FRONT["bundle"] = "com.apple.Terminal"
    assert t.check(FOCUS, measured) is measured
    assert statuses(t) == [status]


def test_locked_non_gating_check_stays_info(t):
    t.PRE_FRONT["bundle"] = LOCKED
    t.check("focus: new-tab (target=_blank) click activates Chrome?", True, gating=False)
    assert statuses(t) == ["INFO"]


def test_not_exercised_alone_exits_0_and_is_counted(t):
    t.PRE_FRONT["bundle"] = LOCKED
    t.check(OTHER, True)
    for name in (FOCUS, FRONTMOST, "focus: frontmost app restored after new-tab click"):
        t.check(name, True)
    t.check("B6 info", True, gating=False)
    rc = t.exit_code(t.RESULTS)
    assert rc == 0
    assert t.summary(t.RESULTS, rc) == "SUMMARY: 1 PASS, 0 FAIL, 3 not exercised, 1 INFO; exit 0"


def test_real_fail_still_exits_1_alongside_not_exercised(t):
    t.PRE_FRONT["bundle"] = LOCKED
    t.check(FOCUS, True)
    t.check(OTHER, False)
    rc = t.exit_code(t.RESULTS)
    assert rc == 1
    assert "1 FAIL" in t.summary(t.RESULTS, rc) and "1 not exercised" in t.summary(t.RESULTS, rc)


def test_unlocked_summary_reports_zero_not_exercised(t):
    t.PRE_FRONT["bundle"] = "com.apple.Terminal"
    t.check(FOCUS, True)
    rc = t.exit_code(t.RESULTS)
    assert rc == 0
    assert t.summary(t.RESULTS, rc) == "SUMMARY: 1 PASS, 0 FAIL, 0 not exercised, 0 INFO; exit 0"


def report_all_but(t, skipped):
    for name in t.ALL_CHECKS:
        if name not in skipped:
            t.check(name, True)


def test_checks_the_run_never_reported_fail_it_by_name(t, capsys):
    t.PRE_FRONT["bundle"] = "com.apple.Terminal"
    skipped = set(t.ALL_CHECKS[219:222]) | {t.ALL_CHECKS[3]}
    report_all_but(t, skipped)
    capsys.readouterr()
    t.fail_unreported()
    rows = [(st, n) for st, n, *_ in t.RESULTS if n in skipped]
    assert sorted(rows) == sorted(("FAIL", n) for n in skipped)
    out = capsys.readouterr().out.splitlines()
    assert sorted(line.split(" — ")[0] for line in out) == sorted(f"FAIL {n}" for n in skipped)
    assert t.exit_code(t.RESULTS) == 1


def test_a_focus_check_the_run_never_reported_fails_on_a_locked_screen(t):
    t.PRE_FRONT["bundle"] = LOCKED
    report_all_but(t, {FOCUS, FRONTMOST})
    t.fail_unreported()
    rows = sorted((st, n) for st, n, *_ in t.RESULTS if n in (FOCUS, FRONTMOST))
    assert rows == [("FAIL", FOCUS), ("FAIL", FRONTMOST)]
    assert t.exit_code(t.RESULTS) == 1


def test_a_run_that_reported_every_check_gains_no_row(t):
    t.PRE_FRONT["bundle"] = LOCKED
    report_all_but(t, {OTHER})
    t.check(OTHER, False)
    before = list(t.RESULTS)
    t.fail_unreported()
    assert t.RESULTS == before


def test_a_reported_name_does_not_cover_an_unreported_name_it_starts_with(t):
    t.PRE_FRONT["bundle"] = "com.apple.Terminal"
    report_all_but(t, {"back"})
    assert any(n.startswith("back: ") for _, n, *_ in t.RESULTS)
    reported = len(t.RESULTS)
    t.fail_unreported()
    assert [(st, n) for st, n, *_ in t.RESULTS[reported:]] == [("FAIL", "back")]
