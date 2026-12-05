import asyncio, json, sys
sys.path.insert(0, sys.argv[1])
from abx.cdp import CDP
from abx import chrome
WALK = """function () {
  const out = [];
  let n = 0; for (let e = this; e && n++ < 40; e = e.parentNode || e.host) {
    if (e.nodeType === 11) { out.push('#shadow(' + (e.host.shadowRoot === e ? 'exposed' : 'hidden') + ')'); continue; }
    if (e.nodeType !== 1) { out.push(e.nodeName); continue; }
    out.push(e.localName + (e.getAttribute('role') ? '[role=' + e.getAttribute('role') + ']' : '') + (e.type && e.localName==='input' ? '[type=' + e.type + ']' : '') + (e.id ? '#' + e.id : ''));
    if (e.id && e.parentNode === document.body) break;
  }
  return out.join(' < ');
}"""
async def main():
    cdp = await CDP.connect(chrome.ws_url(9341))
    t = next(t for t in (await cdp.send("Target.getTargets"))["targetInfos"] if t["type"] == "page" and "ua.html" in t["url"])
    sid = (await cdp.send("Target.attachToTarget", {"targetId": t["targetId"], "flatten": True}))["sessionId"]
    s = lambda m, p=None: cdp.send(m, p, session_id=sid)
    ctx = (await s("Page.createIsolatedWorld", {"frameId": t["targetId"], "worldName": "exp"}))["executionContextId"]
    doc = await s("Runtime.evaluate", {"expression": "[...document.body.children].filter(e => e.id).map(e => e.id)", "returnByValue": True, "contextId": ctx})
    print("chrome:", (await cdp.send("Browser.getVersion"))["product"])
    for eid in doc["result"]["value"]:
        o = await s("Runtime.evaluate", {"expression": f"document.getElementById({eid!r})", "contextId": ctx})
        bid = (await s("DOM.describeNode", {"objectId": o["result"]["objectId"]}))["node"]["backendNodeId"]
        q = (await s("DOM.getContentQuads", {"backendNodeId": bid}))["quads"]
        if not q: print(eid, "no box"); continue
        xs, ys = q[0][0::2], q[0][1::2]
        x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
        seen = {}
        for fx in (0.05, 0.2, 0.35, 0.5, 0.65, 0.8, 0.95):
            for fy in (0.25, 0.5, 0.75):
                r = await s("DOM.getNodeForLocation", {"x": int(x0 + fx * w), "y": int(y0 + fy * h), "includeUserAgentShadowDOM": True, "ignorePointerEventsNone": False})
                obj = (await s("DOM.resolveNode", {"backendNodeId": r["backendNodeId"], "executionContextId": ctx}))["object"]

                chain = (await cdp.send("Runtime.callFunctionOn", {"objectId": obj["objectId"], "functionDeclaration": WALK, "returnByValue": True}, session_id=sid, timeout=3))["result"].get("value")
                seen.setdefault(chain, []).append(f"{fx},{fy}")
        print(f"== {eid}")
        for c, pts in seen.items(): print(f"PT {len(pts):2d}: {c}")
asyncio.run(main())
