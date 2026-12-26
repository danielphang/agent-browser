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
from abx.page import SETTLE_JS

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
        monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)
        monkeypatch.setattr(cli.sys, "platform", "darwin")
        monkeypatch.setattr(pace, "Pacer", functools.partial(pace.Pacer, sleep=no_sleep))
        for name in ("ABX_PROFILE", "ABX_AGENT", "ABX_PACE", "ABX_MAX_WAIT"):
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


@pytest.fixture
def back(held_site, monkeypatch, capsys):
    """#275: `abx back` on held_site's ABX_HOME, with a fake Chrome whose tab is on `here` and has `prev` before it in
    its history; Page.navigateToHistoryEntry loads `prev` as a new document with HTTP 200. back(prev, here) returns
    (exit code, stdout lines, every CDP method Chrome received)."""
    tab, sent = {}, []

    def answer(method, params):
        if method == "Page.navigateToHistoryEntry":
            tab["at"], tab["doc"] = params["entryId"], tab["doc"] + 1
        url = tab["urls"][tab["at"]]
        value = {cli.DOC_JS: [tab["doc"], 200], "[location.href, document.title]": [url, "Page"],
                 SETTLE_JS: [url, 4, "complete", 0]}.get(params.get("expression"), ["Page", []])
        return {"Target.getTargets": {"targetInfos": [{"targetId": "T", "type": "page", "url": url}]},
                "Target.attachToTarget": {"sessionId": "S"},
                "Page.getNavigationHistory": {"currentIndex": tab["at"],
                                              "entries": [{"id": i, "url": u} for i, u in enumerate(tab["urls"])]},
                "Page.createIsolatedWorld": {"executionContextId": 1},
                "Runtime.evaluate": {"result": {"value": value}}}.get(method, {})

    def handler(ws):
        for raw in ws:
            msg = json.loads(raw)
            sent.append(msg["method"])
            ws.send(json.dumps({"id": msg["id"], "result": answer(msg["method"], msg.get("params", {}))}))

    with serve(handler, "127.0.0.1", 0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.socket.getsockname()[1]
        monkeypatch.setattr(chrome, "ensure", lambda *a: f"ws://127.0.0.1:{port}/devtools/browser/fake")
        monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)
        monkeypatch.setenv("ABX_PORT", str(port))
        monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
        monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)

        def go(prev, here):
            tab.update(urls=[prev, here], at=1, doc=1.0)
            return (*run_abx(["back"], capsys), sent)
        yield go


def test_back_out_of_a_held_site_loads_the_free_one_at_once_and_keeps_the_hold(held_site, back, tmp_path):
    """Leaving a site sends it nothing: `back` paces on the page it loads, not on the one it leaves."""
    set_hold, _ = held_site
    set_hold(3600)
    held = json.loads((tmp_path / "pacing.json").read_text())
    code, out, sent = back("https://example.org/", "https://example.com/")
    st = json.loads((tmp_path / "pacing.json").read_text())
    assert (code, out[0]) == (0, "ok"), out
    assert "url=https://example.org/ title=Page" in out
    assert "Page.navigateToHistoryEntry" in sent
    assert st["next"]["example.com"] == held["next"]["example.com"]
    assert st["backoff"]["example.com"] == 5


def test_back_into_a_site_held_over_the_limit_is_refused_and_names_it(held_site, back, tmp_path):
    """Going back to a held site is a retry there (TELLS D12): refused at once like `open`, nothing sent."""
    set_hold, _ = held_site
    set_hold(3600)
    state = (tmp_path / "pacing.json").read_bytes()
    code, out, sent = back("https://example.com/", "https://example.org/")
    assert code == 1
    assert re.fullmatch(r"error: paced: next act on example\.com allowed in 3(599|600)s "
                        r"\(backoff after HTTP 429/503\); not waiting", out[0]), out
    assert "Page.navigateToHistoryEntry" not in sent
    assert (tmp_path / "pacing.json").read_bytes() == state


def test_with_abx_max_wait_unset_an_act_sleeps_at_most_9_minutes(held_site, monkeypatch, capsys):
    """#256: SKILL.md tells agents an act sleeps at most 9 min for pacing and to run acts with a 10-minute timeout. A
    535 s hold is slept; a 545 s hold is refused."""
    set_hold, sent = held_site
    slept = []
    monkeypatch.setattr(pace, "Pacer", functools.partial(pace.Pacer, sleep=slept.append))
    set_hold(535)
    run_abx(["open", "https://example.com/"], capsys)
    assert len(slept) == 1 and 530 < slept[0] <= 535, slept
    set_hold(545)
    code, out = run_abx(["open", "https://example.com/"], capsys)
    assert code == 1
    assert re.fullmatch(r"error: paced: next act on example\.com allowed in 54[45]s "
                        r"\(backoff after HTTP 429/503\); not waiting", out[0]), out
    assert len(slept) == 1
