"""Reviewer repro (code path only, fake CDP like abx/tests/test_status.py): act() leaves self.url == "" when
Tab.location() times out (the 'url=? (page still loading)' line), but check_status's own DOC_JS read can still succeed
afterwards with status 429. Where does the hold land?"""
import asyncio, json, sys, tempfile
from pathlib import Path
sys.path.insert(0, "tests")
from test_status import FakeCDP, run_in

tmp = Path(tempfile.mkdtemp())
run = run_in(tmp, ["snapshot"], FakeCDP("http://busy.test/x", doc=(2.0, 429)))
run.url = ""  # what act() sets when location() returned ["", ""]
asyncio.run(run.check_status(1.0))
st = json.loads((tmp / "pacing.json").read_text())
print("lines:", run.lines)
print("backoff:", st.get("backoff"), "next keys:", list(st["next"]))
