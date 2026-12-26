"""#163: a page that cuts text between the two halves of an emoji leaves a lone UTF-16 surrogate, which CDP sends as
\\ud83d. abx must still print `ok` on line 1, exit 0 and log the command. Drives cli.main against a fake Chrome on a
local websocket; no Chrome needed."""
import json
import threading

import pytest
from websockets.sync.server import serve

from abx import chrome, cli

URL, TITLE, TEXT = "http://127.0.0.1/review.html", "Review", "Loved the noodles \ud83d…"


def answer(msg):
    params = msg.get("params", {})
    return {
        "Target.getTargets": {"targetInfos": [{"targetId": "T", "type": "page", "url": URL}]},
        "Target.attachToTarget": {"sessionId": "S"},
        "Accessibility.getFullAXTree": {"nodes": []},  # #167: `text` lists the page's frames (none here)
        "Page.createIsolatedWorld": {"executionContextId": 1},
        "Runtime.evaluate": {"result": {"value": [URL, TITLE] if "document.title" in params.get("expression", "")
                                        else TEXT}},
    }.get(msg["method"], {})


@pytest.fixture
def fake_chrome(monkeypatch, tmp_path):
    def handler(ws):
        for raw in ws:
            msg = json.loads(raw)
            ws.send(json.dumps({"id": msg["id"], "result": answer(msg)}))

    with serve(handler, "127.0.0.1", 0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.socket.getsockname()[1]
        monkeypatch.setattr(chrome, "ensure", lambda *a: f"ws://127.0.0.1:{port}/devtools/browser/fake")
        monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)
        monkeypatch.setattr(cli.sys, "platform", "darwin")
        for name in ("ABX_PROFILE", "ABX_AGENT"):
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv("ABX_HOME", str(tmp_path))
        monkeypatch.setenv("ABX_PORT", str(port))
        (tmp_path / "agents").mkdir()
        (tmp_path / "agents" / "main.json").write_text(json.dumps({"targetId": "T"}))
        yield tmp_path


def test_text_ending_in_half_an_emoji_prints_ok_and_logs_one_row(fake_chrome, capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(["text"])
    out = capsys.readouterr().out.splitlines()
    assert e.value.code == 0
    assert out[0] == "ok"
    assert out[1].startswith("Loved the noodles ")
    assert out[1] == "Loved the noodles \\ud83d…"
    rows = [json.loads(ln) for f in fake_chrome.glob("runs/*/actions.jsonl") for ln in f.read_text().splitlines()]
    assert [(r["command"], r["result"]) for r in rows] == [("text", "ok")]
