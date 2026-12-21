"""#327 rf2 coder (rf1-coder/count_hits.py on this coder's ports): how many hit tests (Tab.hit_at, one
DOM.getNodeForLocation and one WHEEL_JS call each) a plain
`scroll down <px>` makes, and how long it takes in-process, on the given pages. Each load is fresh (`abx open` first).
Chrome 9347, server 8790 (up.sh). Usage: uv run --project <abx dir> python count_hits.py <px> <page> [<page> ...]"""
import asyncio
import os
import sys
import time

from abx import cli, page

SV = "/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/c327rf2"
ENV = {**os.environ, "ABX_PORT": "9347", "ABX_HOME": f"{SV}/home-count", "ABX_PROFILE": f"{SV}/prof",
       "ABX_PACE": "0", "ABX_AGENT": "count"}
hits = 0
hit_at = page.Tab.hit_at


async def counted(self, x, y):
    global hits
    hits += 1
    return await hit_at(self, x, y)
page.Tab.hit_at = counted


async def command(*argv):
    run = cli.Run(cli.parser().parse_args(argv), ENV)
    run.state_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        return await run.main()
    finally:
        await run.close()

px, pages = sys.argv[1], sys.argv[2:]
for i in range(3):
    for p in pages:
        asyncio.run(command("open", f"http://127.0.0.1:8790/{p}&tag=count{i}"))
        hits, t0 = 0, time.monotonic()
        lines, code = asyncio.run(command("scroll", "down", px))
        print(f"{p} run {i + 1}: exit={code} hit tests={hits} in-process {time.monotonic() - t0:.2f} s")
