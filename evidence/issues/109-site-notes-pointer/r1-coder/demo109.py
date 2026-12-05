"""Drive Run.act with the shipped skills/browser/sites folder (no Chrome: the test fake), print the lines abx would."""
import asyncio, sys, tempfile
sys.path.insert(0, "tests")
from abx import chrome, cli
from abx.page import Tab
from test_site_notes import FakeCDP
chrome.frontmost = lambda: (1, "x"); chrome.restore_front = lambda b, p: None
home, state = tempfile.mkdtemp(), {}
for href in ["https://www.baylandsgolflinks.com/", "https://www.baylandsgolflinks.com/rates", "https://nonotes.test/"]:
    run = cli.Run(cli.parser().parse_args(["open", href]), {"ABX_HOME": home, "ABX_PACE": "0"})
    run.state = state
    run.cdp = FakeCDP(href); run.tab = Tab(run.cdp, "T", "S")
    async def go(): pass
    asyncio.run(run.act("open", go, "x"))
    print(f"--- abx open {href}"); print("\n".join(["ok"] + run.lines))
print("state:", state)
