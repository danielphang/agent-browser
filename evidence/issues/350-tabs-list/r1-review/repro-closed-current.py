"""r1 review: `abx tabs` when the current tab closes between attach's Target.getTargets and cmd_tabs's own call
(a login popup that closes itself). Fake browser, no Chrome: the first target list has C, the second does not.
    cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py"""
import asyncio, json, sys, tempfile
from pathlib import Path
from abx import chrome, cli

def page(tid, opener=None):
    return {"targetId": tid, "type": "page", "url": f"http://x/{tid}", "title": tid, "openerId": opener}

class Browser:
    handlers = {}
    def __init__(self):
        self.calls = 0
    async def send(self, method, params=None, **kw):
        self.calls += 1
        pages = [page("R"), page("B", "R")] + ([page("C", "B")] if self.calls == 1 else [])
        return {"targetInfos": pages}
    async def attach(self, tid):
        return "S-" + tid
    async def close(self):
        pass

home = Path(tempfile.mkdtemp())
(home / "agents").mkdir()
(home / "agents" / "main.json").write_text(json.dumps({"targetId": "C", "seen": ["R", "B", "C"]}))
chrome.ensure = lambda port, profile: "ws://fake"
chrome.frontmost = lambda: (1, "x")
chrome.restore_front = lambda before, port: None
async def connect(url, **kw):
    return Browser()
cli.CDP.connect = connect
cli.Run.error_shot = lambda self: asyncio.sleep(0)
run = cli.Run(cli.parser().parse_args(["tabs"]), {"ABX_HOME": str(home), "ABX_PORT": "9399"})
async def go():
    try:
        return await run.main()
    finally:
        await run.close()
lines, code = asyncio.run(go())
print("\n".join(lines)); print("exit", code)
