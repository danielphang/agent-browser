"""#185: a page that stops answering (a JS dialog abx did not open, or a hung page) must end the command with the exit-3
hand-off SKILL.md tells agents to stop on, and the action log must keep only the length of what was typed. Drives
cli.main against a fake Chrome on a local websocket: the browser answers, the page's session never does, and the real
CDP client times out. No Chrome needed."""
import functools
import json
import threading

import pytest
from websockets.sync.server import serve

from abx import chrome, cli

BROWSER = {"Target.getTargets": {"targetInfos": [{"targetId": "T", "type": "page", "url": "http://127.0.0.1/"}]},
           "Target.attachToTarget": {"sessionId": "S"}}


@pytest.fixture
def hung_page(monkeypatch, tmp_path):
    def handler(ws):
        for raw in ws:
            msg = json.loads(raw)
            if "sessionId" not in msg:
                ws.send(json.dumps({"id": msg["id"], "result": BROWSER.get(msg["method"], {})}))

    with serve(handler, "127.0.0.1", 0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.socket.getsockname()[1]
        monkeypatch.setattr(chrome, "ensure", lambda *a: f"ws://127.0.0.1:{port}/devtools/browser/fake")
        monkeypatch.setattr(cli.CDP, "connect", functools.partial(cli.CDP.connect, timeout=0.2))
        monkeypatch.setattr(cli.sys, "platform", "darwin")
        for name in ("ABX_PROFILE", "ABX_PROFILE_NAME"):
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv("ABX_HOME", str(tmp_path))
        monkeypatch.setenv("ABX_PORT", str(port))
        monkeypatch.setenv("ABX_AGENT", "shopper")
        (tmp_path / "agents").mkdir()
        (tmp_path / "agents" / "shopper.json").write_text(json.dumps({"targetId": "T", "snapshot": {"targetId": "T"}}))
        yield tmp_path


def run_abx(argv, capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    return e.value.code, capsys.readouterr().out.splitlines()


def test_hung_page_hands_off_with_exit_3(hung_page, capsys):
    code, out = run_abx(["snapshot"], capsys)
    assert code == 3
    assert out[0].startswith("error: page not responding (JS dialog open, or page hung)")
    assert '"shopper" window' in out[0]


def test_typed_text_stays_out_of_the_action_log(hung_page, capsys):
    run_abx(["type", "e12", "hunter2 pw"], capsys)
    log = next(hung_page.glob("runs/*/actions.jsonl")).read_text()
    assert "hunter2" not in log
    (row,) = map(json.loads, log.splitlines())
    assert row["args"]["text"] == "<10 chars>"
