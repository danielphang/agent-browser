"""#327 r1 verifier diagnosis (not shipped code): on shadowmodal.html?dialog, what does DOM.getNodeForLocation return
over the dialog's ::backdrop, and what does Runtime.callFunctionOn see as `this` there? Same Chrome as repro.sh
(9343). Usage: uv run --project <wt>/abx python diag_backdrop.py"""
import asyncio, json, urllib.request
from abx.cdp import CDP

async def main():
    t = await asyncio.to_thread(lambda: json.load(urllib.request.urlopen("http://127.0.0.1:9343/json/new?about:blank", timeout=5) if False else urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:9343/json/new?http://127.0.0.1:8792/shadowmodal.html?dialog%26tag=diag", method="PUT"), timeout=5)))
    c = await CDP.connect(t["webSocketDebuggerUrl"])
    await asyncio.sleep(1.5)
    await c.send("DOM.getDocument", {"depth": 0})
    for x, y in [(60, 400), (1140, 400), (600, 400), (600, 40)]:
        r = await c.send("DOM.getNodeForLocation", {"x": x, "y": y, "includeUserAgentShadowDOM": True, "ignorePointerEventsNone": False})
        d = (await c.send("DOM.describeNode", {"backendNodeId": r["backendNodeId"]}))["node"]
        o = (await c.send("DOM.resolveNode", {"backendNodeId": r["backendNodeId"]}))["object"]
        f = await c.send("Runtime.callFunctionOn", {"objectId": o["objectId"], "returnByValue": True,
              "functionDeclaration": "function(){return [Object.prototype.toString.call(this), typeof this.getRootNode, this.nodeType ?? null]}"})
        print(f"({x},{y}) node: nodeName={d.get('nodeName')} pseudoType={d.get('pseudoType')} nodeType={d.get('nodeType')} "
              f"object: className={o.get('className')} description={o.get('description')} this={f['result'].get('value')}")
    await c.send("Target.closeTarget", {"targetId": t["id"]})

asyncio.run(main())
