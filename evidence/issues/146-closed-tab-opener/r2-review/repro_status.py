"""R2 reviewer repro (finding R2-1): after a click/press whose tab closes itself, Run.act's check_status compares
the CLOSED tab's document identity with the OPENER's, always sees a "new document", and reports the opener's old
HTTP status as if this act loaded it. Reuses the fake Chrome in abx/tests/test_tab_closes.py; the only change is
that the opener A's document was served with HTTP 404 (or 429). Run from abx/: uv run pytest -q <this file>."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "abx" / "tests"))
from test_tab_closes import FakeChrome, browser, run_abx  # noqa: E402,F401

from abx import cli  # noqa: E402


def opener_status(status):
    class OpenerServedWith(FakeChrome):
        def page(self, tid, method, params):
            if tid == "A" and method == "Runtime.evaluate" and params["expression"] == cli.DOC_JS:
                return {"result": {"type": "list", "value": [65.0, status]}}
            return super().page(tid, method, params)
    return OpenerServedWith


def test_closing_press_reports_the_openers_old_404(browser, capsys):
    browser.__class__ = opener_status(404)
    run_abx(["text"], capsys)                       # adopt B (the picker A opened)
    code, out, _ = run_abx(["press", "Enter"], capsys)  # B closes itself on Enter
    print("OUT", json.dumps(out))
    assert code == 0 and "closed tab: http://site.test/picker" in out
    assert "HTTP 404" in out, "expected the misattributed status line"


def test_closing_press_logs_the_openers_status_in_actions_jsonl(browser, capsys, tmp_path):
    browser.__class__ = opener_status(404)
    run_abx(["text"], capsys)
    run_abx(["press", "Enter"], capsys)
    rows = [json.loads(line) for p in (tmp_path / "runs").rglob("actions.jsonl") for line in p.read_text().splitlines()]
    press = [r for r in rows if r["command"] == "press"][-1]
    print("ROW", json.dumps(press))
    assert press["status"] == 404
