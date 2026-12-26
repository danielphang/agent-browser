"""#140: the per-window caps checks (#12) in stealth-check/t_abx.py pass for a correct abx whatever open gaps pacing
draws. Before an act, pacing waits for the later of the previous act's gap and the cap; when the gaps ran long, the
third open waited for its gap, logged no cap, and the check failed."""
import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path

import pytest

from abx import pace

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"


@pytest.fixture
def t(tmp_path, monkeypatch):
    """A fresh copy of the harness module: no CLI args from pytest, scratch dirs under tmp_path, no real server."""
    monkeypatch.setattr(sys, "argv", [str(HARNESS)])
    monkeypatch.setenv("ABX_IT_BASE", str(tmp_path))
    spec = importlib.util.spec_from_file_location("t_abx_under_test", HARNESS)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "BusyServer", NoServer)
    return mod


class NoServer:
    def __init__(self, *a):
        pass

    def serve_forever(self):
        pass

    def shutdown(self):
        pass


class FixedGap:
    def __init__(self, s):
        self.s = s

    def lognormvariate(self, mu, sigma):
        return self.s


def abx_open(t, gap, env_extra=()):
    """`abx open URL` as the harness sees it: paced by the real Pacer on a fake clock with every gap `gap` seconds,
    the server hit, the action-log row, the stderr pacing line. Each open takes 1 s."""
    now = [1_800_000_000.0]

    def sleep(s):
        now[0] += s

    def run(cmd, url, env, timeout=120):
        p = pace.Pacer(t.HOME / "pacing.json", clock=lambda: now[0], sleep=sleep, rng=FixedGap(gap),
                       env=dict(env, **dict(env_extra)))
        t0, err = now[0], io.StringIO()
        with contextlib.redirect_stderr(err):
            waited = p.before(pace.domain_of(url))
        t.OK_HITS.append((now[0], "/" + url.rsplit("/", 1)[-1]))
        now[0] += 1.0
        p.after(cmd, pace.domain_of(url))
        log = t.HOME / "runs" / "2026-12-19" / "actions.jsonl"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as f:
            f.write(json.dumps({"args": {"url": url}, "waited_s": round(waited, 3), "cap": p.cap}) + "\n")
        return t.R((cmd, url), 0, f"ok\nurl={url} title=ok\n", err.getvalue(), t0, now[0])

    return run


def caps_lines(t):
    return [status for status, name, *_ in t.RESULTS if name.startswith("caps:")]


@pytest.mark.parametrize("gap", [5.0, 26.0])
def test_caps_checks_pass_whatever_gap_pacing_draws(t, monkeypatch, gap):
    monkeypatch.setattr(t, "abx", abx_open(t, gap))
    t.check_caps()
    assert caps_lines(t) == ["PASS", "PASS"]


def test_caps_checks_fail_when_abx_paces_nothing(t, monkeypatch):
    monkeypatch.setattr(t, "abx", abx_open(t, 26.0, env_extra={"ABX_PACE": "0"}))
    t.check_caps()
    assert caps_lines(t) == ["FAIL", "FAIL"]
