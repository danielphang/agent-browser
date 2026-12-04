# rf2-verifier: R2-1 end to end through Run.check_status (not Pacer directly), then the retry's pacer.before().
# `abx open http://a.test/` -> redirect -> http://b.test/x answers 429; 15 s later the agent retries the same url.
# Fakes stand in for Chrome (tests/test_status.py FakeCDP); a real redirect to a non-localhost domain is not run
# because pacing is skipped for localhost/127.0.0.1 (pace.pace_skipped) and no real sites are allowed.
import asyncio, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / "abx" / "tests"))
from test_status import FakeCDP, run_in
tmp = pathlib.Path(tempfile.mkdtemp())
run = run_in(tmp, ["snapshot"], FakeCDP("http://b.test/x", doc=(2.0, 429)))
t = [1000.0]; slept = []
run.pacer.clock, run.pacer.sleep = (lambda: t[0]), slept.append
run.url, run.domain = "http://b.test/x", "a.test"   # act(): self.domain = act domain, self.url = landed url
asyncio.run(run.check_status(1.0))
print("lines:", run.lines)
st = json.loads((tmp / "pacing.json").read_text())
print("backoff:", st["backoff"])
t[0] += 15
w = run.pacer.before("a.test")
print(f"retry before('a.test') 15 s later waits: {w:.0f}s")
print("PASS" if w >= 100 else "FAIL: act domain not held")
