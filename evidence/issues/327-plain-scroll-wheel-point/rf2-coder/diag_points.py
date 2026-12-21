"""#327 rf2 coder diagnosis (not shipped code; r2-verifier/diag_points.py on this coder's Chrome 9347 and server 8790).
What WHEEL_JS (no target) answers at the centre and at the grid points (0.1, 0.5), (0.9, 0.5), (0.5, 0.1) and
(0.5, 0.9) on the modal pages and on the pages where a plain `scroll` should leave the central point (bigpanel.html,
dockpanel.html, midfield.html). Usage: uv run --project <abx project> python diag_points.py"""
import asyncio, json, urllib.request
from abx.cdp import CDP
from abx.page import WHEEL_JS

DESC = ("function(){const n=this instanceof Node?this:this.element;const r=n.getBoundingClientRect?.();"
        "return [n.nodeName, n.id||'', (n.textContent||'').slice(0,20), r&&[r.x,r.y,r.width,r.height].map(Math.round)]}")
AT = [(0.5, 0.5), (0.1, 0.5), (0.9, 0.5), (0.5, 0.1), (0.5, 0.9)]


async def page(url):
    req = urllib.request.Request(f"http://127.0.0.1:9347/json/new?{url}", method="PUT")
    t = await asyncio.to_thread(lambda: json.load(urllib.request.urlopen(req, timeout=5)))
    c = await CDP.connect(t["webSocketDebuggerUrl"])
    await asyncio.sleep(1.5)
    await c.send("DOM.getDocument", {"depth": 0})
    vp = (await c.send("Runtime.evaluate", {"expression": "[innerWidth, innerHeight]", "returnByValue": True}))["result"]["value"]
    print(f"{url}  viewport={vp}")
    for fx, fy in AT:
        x, y = vp[0] * fx, vp[1] * fy
        r = await c.send("DOM.getNodeForLocation", {"x": round(x), "y": round(y), "includeUserAgentShadowDOM": True,
                                                    "ignorePointerEventsNone": False})
        o = (await c.send("DOM.resolveNode", {"backendNodeId": r["backendNodeId"]}))["object"]
        d = (await c.send("Runtime.callFunctionOn", {"objectId": o["objectId"], "returnByValue": True,
                                                    "functionDeclaration": DESC}))["result"].get("value")
        w = (await c.send("Runtime.callFunctionOn", {"objectId": o["objectId"], "returnByValue": True,
                                                    "functionDeclaration": WHEEL_JS, "arguments": [{"value": None}]}))
        print(f"  ({x:.0f},{y:.0f}) hit={d}  WHEEL_JS(null)={w['result'].get('value')!r}")
    await c.send("Target.closeTarget", {"targetId": t["id"]})


async def main():
    for u in ["absoverlay.html?kind=aria", "absoverlay.html?kind=plain", "absoverlay.html?kind=bare",
              "absmodal.html?kind=aria", "absmodal.html?kind=plain", "overlaid.html?kind=aria",
              "overlaid.html?kind=dialog", "overlaid.html?kind=overlay%26shadow", "shadowmodal.html?aria",
              "bigpanel.html?", "dockpanel.html?", "midfield.html?", "pseudo.html?"]:
        await page(f"http://127.0.0.1:8790/{u}%26tag=diagrf2")

asyncio.run(main())
