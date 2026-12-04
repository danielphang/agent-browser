"""getNodeForLocation coordinate space: viewport or document? Scroll tall.html by wheel 1500 px, then probe."""
import asyncio, json, sys
from abx import chrome
from abx.cdp import CDP
from abx.page import Tab
async def main():
    c = await CDP.connect(chrome.ws_url(9337))
    tid = json.load(open(sys.argv[1]))["targetId"]
    t = Tab(c, tid, await c.attach(tid))
    print("scrollY", await t.eval("scrollY"), "dpr", await t.eval("devicePixelRatio"))
    for y in (50, 600, 1550, 2600):
        try:
            r = await t.send("DOM.getNodeForLocation", {"x": 50, "y": y, "includeUserAgentShadowDOM": True, "ignorePointerEventsNone": False})
            oid = await t._object(r["backendNodeId"])
            r2 = await t.send("Runtime.callFunctionOn", {"objectId": oid, "functionDeclaration": "function(){return this.id||this.nodeName}", "returnByValue": True})
            print("y", y, "->", r2["result"]["value"])
        except Exception as e:
            print("y", y, "->", e)
    print("elementFromPoint(50,50):", await t.eval("document.elementFromPoint(50,50).id"))
    await c.close()
asyncio.run(main())
