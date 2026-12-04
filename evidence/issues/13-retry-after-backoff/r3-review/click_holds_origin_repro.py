"""r3-review: a click from search.test to busy.test (429) also holds search.test, and repeats double its streak."""
import asyncio, json, sys
sys.path.insert(0, "tests")  # run from abx/
from test_status import FakeCDP, run_in

import pathlib, tempfile
tmp = pathlib.Path(tempfile.mkdtemp())
for i in range(2):
    run = run_in(tmp, ["snapshot"], FakeCDP(f"http://busy{i}.test/x", doc=(2.0 + i, 429)))
    run.url, run.domain = f"http://busy{i}.test/x", "search.test"   # act paced on the search page, landed on busy{i}
    asyncio.run(run.check_status(1.0))
    st = json.loads((tmp / "pacing.json").read_text())
    print(f"click {i+1} search.test -> busy{i}.test 429: lines={run.lines}")
    print(f"  backoff streaks={st['backoff']}  search.test held {st['next']['search.test'] - run.pacer.clock():.0f}s")
