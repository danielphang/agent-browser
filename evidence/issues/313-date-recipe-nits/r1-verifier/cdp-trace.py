"""Tell check for #313's cli.py move: `abx type e7 01/15/2028 --clear` on a date field (test_type.DateFieldCDP), with
`act` stubbed to `await fn()`, records every CDP call. Run against main's code and the branch's code; the method
sequence (and the Input events' params) must match. argv[1] = an abx project dir whose tests/ holds test_type.py."""
import asyncio, json, sys
root = sys.argv[1]
sys.path[:0] = [root, root + "/tests"]
import test_type as t
from abx import cli, page

async def act(self, kind, fn, domain=None):
    await fn()

async def no_sleep(_):
    pass

cli.Run.act = act
page.asyncio.sleep = no_sleep
for kind, parts in (("date", t.DATE_PARTS), ("time", t.TIME_PARTS)):
    cdp = t.DateFieldCDP(kind, parts)
    run = cli.Run(cli.parser().parse_args(["type", "e7", "01/15/2028", "--clear"]), {"ABX_HOME": "/tmp/abx-313-trace"})
    run.tab, run.state = t.PageTab(cdp, "T", "S", mouse=(500.0, 600.0)), {"snapshot": {"targetId": "T", "url": t.URL, "doc": 1.0}}
    run.tab.rng.seed(313)
    asyncio.run(run.cmd_type())
    for m, p in cdp.sent:
        print(kind, m, json.dumps({k: v for k, v in p.items() if k in ("type", "key", "text", "backendNodeId", "depth")}, sort_keys=True) if m.startswith(("Input.", "DOM.describe", "DOM.resolve")) else "")
