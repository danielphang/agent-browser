"""#167 spike: what body.innerText and candidate shadow-root readers return in real Chrome, in the abx isolated world.
Usage (from the worktree root, after `abx open <url>` with the same ABX_* env): uv run --project abx python spike.py"""
import asyncio, json, os, sys
from pathlib import Path
from abx import chrome
from abx.cdp import CDP
from abx.page import Tab

EXPRS = dict(arg.split("=", 1) for arg in sys.argv[1:])


async def main():
    home = Path(os.environ["ABX_HOME"])
    tid = json.loads((home / "agents" / f"{os.environ['ABX_AGENT']}.json").read_text())["targetId"]
    cdp = await CDP.connect(chrome.ws_url(int(os.environ["ABX_PORT"])))
    tab = Tab(cdp, tid, await cdp.attach(tid))
    for name, expr in EXPRS.items():
        try:
            print(f"== {name}\n{json.dumps(await tab.eval(expr), ensure_ascii=False)}")
        except Exception as e:
            print(f"== {name}\nERROR {type(e).__name__}: {e}")
    await cdp.close()

asyncio.run(main())
