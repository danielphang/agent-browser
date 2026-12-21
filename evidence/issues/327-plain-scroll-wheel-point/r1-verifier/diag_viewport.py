"""#327 r1 verifier diagnosis (not shipped): the repro Chrome's (9343) viewport and footpanel.html's dock box, and
what WHEEL_JS (branch code) answers on the node hit at sample points over the dock and above it."""
import asyncio, json, urllib.request
from abx.cdp import CDP
from abx import page

async def main():
    t = json.load(urllib.request.urlopen(urllib.request.Request(
        "http://127.0.0.1:9343/json/new?http://127.0.0.1:8792/footpanel.html?tag=diagvp", method="PUT"), timeout=5))
    c = await CDP.connect(t["webSocketDebuggerUrl"])
    await asyncio.sleep(1.5)
    v = (await c.send("Page.getLayoutMetrics"))["cssVisualViewport"]
    r = await c.send("Runtime.evaluate", {"expression": "[innerWidth, innerHeight, JSON.stringify(dock.getBoundingClientRect())]", "returnByValue": True})
    print("cssVisualViewport", v["clientWidth"], v["clientHeight"], "page innerWidth/innerHeight/dock:", r["result"]["value"])
    await c.send("DOM.getDocument", {"depth": 0})
    for x, y in [(586, 407), (586, 700), (586, 760), (312, 700)]:
        h = await c.send("DOM.getNodeForLocation", {"x": x, "y": y, "includeUserAgentShadowDOM": True, "ignorePointerEventsNone": False})
        d = (await c.send("DOM.describeNode", {"backendNodeId": h["backendNodeId"]}))["node"]
        o = (await c.send("DOM.resolveNode", {"backendNodeId": h["backendNodeId"]}))["object"]
        w = await c.send("Runtime.callFunctionOn", {"objectId": o["objectId"], "functionDeclaration": page.WHEEL_JS,
                                                    "arguments": [{"value": None}], "returnByValue": True})
        print(f"({x},{y}) hit {d.get('nodeName')} {d.get('attributes')} WHEEL_JS -> {w['result'].get('value')}")
    await c.send("Target.closeTarget", {"targetId": t["id"]})

asyncio.run(main())
