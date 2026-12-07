"""#189: an act whose pacing wait is longer than ABX_MAX_WAIT (default under the agent's 600 s tool timeout) ends at
once: line 1 is `error: paced: next act on <site> allowed in Ns (<reason>); not waiting`, exit 1, nothing reaches the
page, no screenshot, and pacing.json is unchanged. Drives cli.main against a fake Chrome on a local websocket; no
Chrome needed."""
import functools
import json
import re
import threading
import time

import pytest
from websockets.sync.server import serve

from abx import chrome, cli, pace

BROWSER = {"Target.getTargets": {"targetInfos": [{"targetId": "T", "type": "page", "url": "http://127.0.0.1/"}]},
           "Target.attachToTarget": {"sessionId": "S"}}


def no_sleep(s):
    raise AssertionError(f"abx slept {s:.0f}s")


@pytest.fixture
def held_site(monkeypatch, tmp_path):
    """A fake Chrome and an ABX_HOME whose pacing.json holds example.com after five 429s in a row; returns
    (set_hold, sent): set_hold(seconds) writes the hold, sent lists every CDP method Chrome received."""
    sent = []

    def handler(ws):
        for raw in ws:
            msg = json.loads(raw)
            sent.append(msg["method"])
            ws.send(json.dumps({"id": msg["id"], "result": BROWSER.get(msg["method"], {})}))

    def set_hold(seconds):
        (tmp_path / "pacing.json").write_text(json.dumps(
            {"next": {"example.com": time.time() + seconds}, "backoff": {"example.com": 5}}))

    with serve(handler, "127.0.0.1", 0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.socket.getsockname()[1]
        monkeypatch.setattr(chrome, "ensure", lambda *a: f"ws://127.0.0.1:{port}/devtools/browser/fake")
        monkeypatch.setattr(cli.sys, "platform", "darwin")
        monkeypatch.setattr(pace, "Pacer", functools.partial(pace.Pacer, sleep=no_sleep))
        for name in ("ABX_PROFILE", "ABX_PROFILE_NAME", "ABX_AGENT", "ABX_PACE", "ABX_MAX_WAIT"):
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv("ABX_HOME", str(tmp_path))
        monkeypatch.setenv("ABX_PORT", str(port))
        (tmp_path / "agents").mkdir()
        (tmp_path / "agents" / "main.json").write_text(json.dumps({"targetId": "T"}))
        yield set_hold, sent


def run_abx(argv, capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    return e.value.code, capsys.readouterr().out.splitlines()


def acted(sent):
    return [m for m in sent if m.startswith("Input.") or m in ("Page.navigate", "Page.captureScreenshot")]


def test_open_on_a_site_held_for_an_hour_is_refused_at_once(held_site, tmp_path, capsys):
    set_hold, sent = held_site
    set_hold(3600)
    state = (tmp_path / "pacing.json").read_bytes()
    code, out = run_abx(["open", "https://example.com/"], capsys)
    assert code == 1
    assert re.fullmatch(r"error: paced: next act on example\.com allowed in 3(599|600)s "
                        r"\(backoff after HTTP 429/503\); not waiting", out[0]), out
    assert not any(line.startswith("screenshot:") for line in out)
    assert acted(sent) == []
    assert (tmp_path / "pacing.json").read_bytes() == state


def test_abx_max_wait_sets_the_limit(held_site, tmp_path, monkeypatch, capsys):
    """A 2-minute hold is under the default limit; an agent whose tool times out sooner sets ABX_MAX_WAIT."""
    set_hold, sent = held_site
    set_hold(120)
    monkeypatch.setenv("ABX_MAX_WAIT", "60")
    state = (tmp_path / "pacing.json").read_bytes()
    code, out = run_abx(["open", "https://example.com/"], capsys)
    assert code == 1
    assert re.fullmatch(r"error: paced: next act on example\.com allowed in 1(19|20)s "
                        r"\(backoff after HTTP 429/503\); not waiting", out[0]), out
    assert acted(sent) == []
    assert (tmp_path / "pacing.json").read_bytes() == state


@pytest.mark.parametrize("value", ["10m", "abc", "nan", "-1"])
def test_a_bad_abx_max_wait_is_a_usage_error_before_chrome(held_site, monkeypatch, capsys, value):
    """Not a number of seconds >= 0: every command, observe ones too, ends with an `error:` line and exit 2 before
    anything reaches Chrome, like a bad profile setting."""
    set_hold, sent = held_site
    monkeypatch.setenv("ABX_MAX_WAIT", value)
    code, out = run_abx(["snapshot"], capsys)
    assert code == 2
    assert out[0].startswith("error: ABX_MAX_WAIT"), out
    assert sent == []
