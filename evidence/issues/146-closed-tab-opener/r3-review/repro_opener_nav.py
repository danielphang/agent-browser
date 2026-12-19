"""r3 review R3-1 probe: a picker/sign-in popup that navigates its opener and closes itself in the same handler
(`opener.location = '/next'; window.close()`). The opener's new document is one this act loaded, here answered 429.
Uses test_tab_closes.py's fake Chrome; only A's document changes when B closes."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "abx" / "tests"))
from test_tab_closes import FakeChrome, browser, run_abx  # noqa: E402,F401  (browser is the pytest fixture)

from abx import cli  # noqa: E402


class PopupNavigatesOpener(FakeChrome):
    navigated = False

    def page(self, tid, method, params):
        expr = params.get("expression")
        if tid == "A" and self.navigated:
            if expr == cli.DOC_JS:
                return {"result": {"type": "list", "value": [99.0, 429]}}
            if expr == cli.AGE_JS:
                return {"result": {"type": "number", "value": 50.0}}
            if expr == cli.TRANSFER_JS:
                return {"result": {"type": "number", "value": 2048}}
        return super().page(tid, method, params)

    def closing(self, msg):
        tid = super().closing(msg)
        if tid == "B":
            self.navigated = True
        return tid


def test_probe(browser, capsys, tmp_path):
    browser.__class__ = PopupNavigatesOpener
    run_abx(["text"], capsys)
    code, out, secs = run_abx(["press", "Enter"], capsys)
    rows = [json.loads(line) for p in (tmp_path / "runs").rglob("actions.jsonl") for line in p.read_text().splitlines()]
    print("\nabx.cli loaded from", cli.__file__)
    print("PRESS exit", code, f"{secs:.2f}s", out)
    print("ROW status", [r["status"] for r in rows if r["command"] == "press"])
