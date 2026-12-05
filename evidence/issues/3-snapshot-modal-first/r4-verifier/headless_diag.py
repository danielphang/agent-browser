"""r4 verifier diagnostic (throwaway Chrome on port argv[1], already showing headless.html): for each rendered AX-modal
node, print its box and the viewport, and what Tab.on_screen returns. Shows why the open modal is not moved up."""
import asyncio, json, sys, urllib.request
sys.path.insert(0, "abx")
from abx.cdp import CDP
from abx.page import Tab, modal_ids

async def main(port):
    ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    tid = next(t["targetId"] for t in (await cdp.send("Target.getTargets"))["targetInfos"]
               if t["type"] == "page" and "headless.html" in t["url"])
    tab = Tab(cdp, tid, await cdp.attach(tid))
    nodes = (await tab.send("Accessibility.getFullAXTree"))["nodes"]
    ids = modal_ids(nodes)
    print("viewport (w, h, sx, sy):", await tab.viewport())
    print("modal_ids:", ids)
    for b in ids:
        print("box", b, await tab.box(b))
    print("on_screen:", await tab.on_screen(ids))
    await cdp.close()

asyncio.run(main(int(sys.argv[1])))
