"""#327 r2 verifier diagnosis (not shipped code). Same headless Chrome as repro.sh (9346, server 8789).
1. shadowmodal.html?aria: what the hit test finds at (349.5, 178.8), where branch run SA2 wheeled (modal=0 page=600),
   what the branch's WHEEL_JS (no target) answers there, the h2's rect and main's central-half y range.
2. absmodal.html?kind=aria and ?kind=plain: WHEEL_JS (no target) at the centre and at the grid's (0.1, 0.1) point.
Usage: uv run --project <wt>/abx python diag_points.py"""
import asyncio, json, urllib.request
from abx.cdp import CDP
from abx.page import WHEEL_JS

DESC = ("function(){const n=this instanceof Node?this:this.element;const r=n.getBoundingClientRect?.();"
        "return [n.nodeName, n.id||'', n.textContent.slice(0,20), r&&[r.x,r.y,r.width,r.height].map(Math.round)]}")


async def page(url, points):
    req = urllib.request.Request(f"http://127.0.0.1:9346/json/new?{url}", method="PUT")
    t = await asyncio.to_thread(lambda: json.load(urllib.request.urlopen(req, timeout=5)))
    c = await CDP.connect(t["webSocketDebuggerUrl"])
    await asyncio.sleep(1.5)
    await c.send("DOM.getDocument", {"depth": 0})
    vp = (await c.send("Runtime.evaluate", {"expression": "[innerWidth, innerHeight]", "returnByValue": True}))["result"]["value"]
    print(f"{url}  viewport={vp}  main's central half: x {vp[0]/4:.1f}..{3*vp[0]/4:.1f}, y {vp[1]/4:.1f}..{3*vp[1]/4:.1f}")
    for x, y in points(*vp):
        r = await c.send("DOM.getNodeForLocation", {"x": round(x), "y": round(y), "includeUserAgentShadowDOM": True,
                                                    "ignorePointerEventsNone": False})
        o = (await c.send("DOM.resolveNode", {"backendNodeId": r["backendNodeId"]}))["object"]
        d = (await c.send("Runtime.callFunctionOn", {"objectId": o["objectId"], "returnByValue": True,
                                                    "functionDeclaration": DESC}))["result"].get("value")
        w = (await c.send("Runtime.callFunctionOn", {"objectId": o["objectId"], "returnByValue": True,
                                                    "functionDeclaration": WHEEL_JS, "arguments": [{"value": None}]}))
        print(f"  ({x:.1f},{y:.1f}) hit={d}  WHEEL_JS(null)={w['result'].get('value')!r}")
    await c.send("Target.closeTarget", {"targetId": t["id"]})


async def main():
    await page("http://127.0.0.1:8789/shadowmodal.html?aria%26tag=diagsa", lambda w, h: [(349.5, 178.8), (w / 2, h / 2)])
    for k in ("aria", "plain"):
        await page(f"http://127.0.0.1:8789/absmodal.html?kind={k}%26tag=diag{k}",
                   lambda w, h: [(w / 2, h / 2), (w * 0.1, h * 0.1), (w * 0.1, h * 0.1 + 300), (w * 0.1, h * 0.1 + 600)])

asyncio.run(main())
