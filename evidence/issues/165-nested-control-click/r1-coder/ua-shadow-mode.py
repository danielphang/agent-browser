"""Read ShadowRoot.mode on the user-agent root a file input's hit returns, and on an open author root, 3 s timeout."""
import asyncio, sys
sys.path.insert(0, sys.argv[1])
from abx.cdp import CDP
from abx import chrome

async def main():
    cdp = await CDP.connect(chrome.ws_url(9341))
    t = next(t for t in (await cdp.send("Target.getTargets"))["targetInfos"] if t["type"] == "page" and "ua.html" in t["url"])
    sid = (await cdp.send("Target.attachToTarget", {"targetId": t["targetId"], "flatten": True}))["sessionId"]
    s = lambda m, p=None, **k: cdp.send(m, p, session_id=sid, **k)
    ctx = (await s("Page.createIsolatedWorld", {"frameId": t["targetId"], "worldName": "exp"}))["executionContextId"]
    for label, expr in [("open author root (div#host)", "document.getElementById('host').shadowRoot"),
                        ("user-agent root of input#file", None)]:
        if expr:
            oid = (await s("Runtime.evaluate", {"expression": expr, "contextId": ctx}))["result"]["objectId"]
        else:
            o = await s("Runtime.evaluate", {"expression": "document.getElementById('file')", "contextId": ctx})
            bid = (await s("DOM.describeNode", {"objectId": o["result"]["objectId"]}))["node"]["backendNodeId"]
            q = (await s("DOM.getContentQuads", {"backendNodeId": bid}))["quads"][0]
            hit = None
            for fx in (0.02, 0.05, 0.1, 0.2):
                r = await s("DOM.getNodeForLocation", {"x": int(q[0] + fx * (q[2] - q[0])), "y": int((q[1] + q[5]) / 2),
                                                       "includeUserAgentShadowDOM": True, "ignorePointerEventsNone": False})
                ob = (await s("DOM.resolveNode", {"backendNodeId": r["backendNodeId"], "executionContextId": ctx}))["object"]
                print(f"hit at {fx}: {ob.get('className')} {ob.get('description')}", flush=True)
                if ob.get("className") == "ShadowRoot":
                    hit = ob["objectId"]
                    break
            if hit is None:
                print("no hit returned the user-agent ShadowRoot itself; reading it via a hit element's parentNode")
                hit = (await s("Runtime.callFunctionOn", {"objectId": ob["objectId"],
                                                          "functionDeclaration": "function () { let e = this; while (e && e.nodeType !== 11) e = e.parentNode; return e; }"}))["result"]["objectId"]
            oid = hit
        for fn in ["function () { return this.host.shadowRoot === this ? 'exposed' : 'hidden'; }",
                   "function () { return this.mode; }"]:
            try:
                v = (await s("Runtime.callFunctionOn", {"objectId": oid, "functionDeclaration": fn, "returnByValue": True},
                             timeout=3))["result"].get("value")
                print(f"{label}: {fn} -> {v!r}", flush=True)
            except Exception as e:
                print(f"{label}: {fn} -> {type(e).__name__}: no answer within 3 s", flush=True)
                break

asyncio.run(main())
