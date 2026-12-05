"""rf2 coder probe (#12, R2-1): reviewer's section-3 scenario after the fix.
Run: cd abx && uv run python ../evidence/issues/12-pacing-window-caps/rf2-coder/probe_rf2.py"""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "abx" / "tests"))
from test_pace import FakeTime, mk

d = Path(tempfile.mkdtemp()); ft = FakeTime(); p = mk(d, ft)
p.before("example.com"); p.after("act", "example.com"); p.response("example.com", 429)
good = json.loads((d / "pacing.json").read_text())
edited = json.dumps({**good, "caps": {"*": {"1h": 300}}})[:-1] + ",}"
(d / "pacing.json").write_text(edited)
try:
    print("before() returned", p.before("example.com"), "-> NOT FIXED")
except ValueError as e:
    print("before() raised ValueError:", e)
print("file unchanged:", (d / "pacing.json").read_text() == edited, "| slept:", ft.slept)
