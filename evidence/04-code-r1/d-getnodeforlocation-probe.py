"""Does DOM.getNodeForLocation work without DOM.enable? Attaches to the abx agent tab on the scratch Chrome (9337)."""
import asyncio, json, sys
from abx import chrome
from abx.cdp import CDP
async def main():
    c = await CDP.connect(chrome.ws_url(9337))
    tid = json.load(open(sys.argv[1]))["targetId"]
    sid = await c.attach(tid)
    q = (await c.send("DOM.getContentQuads", {"backendNodeId": 5}, session_id=sid))["quads"][0]
    x, y = (q[0] + q[4]) / 2, (q[1] + q[5]) / 2
    r = await c.send("DOM.getNodeForLocation", {"x": round(x), "y": round(y), "includeUserAgentShadowDOM": True,
                                               "ignorePointerEventsNone": False}, session_id=sid)
    print("getNodeForLocation at button centre (no DOM.enable):", r)
    await c.close()
asyncio.run(main())
