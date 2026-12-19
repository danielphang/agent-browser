import asyncio, json, sys
sys.path.insert(0, "/Users/dphang/dev/agent-browser-wt/issue-9/abx")
from abx import chrome
from abx.cdp import CDP, CDPError
from abx.page import Tab
PORT=9337; WEB=8791
def j(x): return json.dumps(x)[:1200]
async def main():
    c = await CDP.connect(chrome.ws_url(PORT))
    t = (await c.send("Target.getTargets"))["targetInfos"]
    tid = next(x["targetId"] for x in t if x["type"]=="page" and "frames.html" in x["url"])
    sid = await c.attach(tid)
    S = lambda m,p=None,s=sid: c.send(m,p,session_id=s)
    for bid in (14, 15, 7):
        try: print("DESCRIBE", bid, j(await S("DOM.describeNode", {"backendNodeId": bid})))
        except CDPError as e: print("DESCRIBE ERR", bid, e)
    ax = (await S("Accessibility.getFullAXTree"))["nodes"]
    print("ROOT props", j(ax[0]))
    same = (await S("DOM.describeNode", {"backendNodeId": 14}))["node"]["frameId"]
    cross = (await S("DOM.describeNode", {"backendNodeId": 15}))["node"]["frameId"]
    # resolve a child-frame node with the MAIN world context
    main = Tab(c, tid, sid)
    try: print("main-world resolve child node", await main.call(9, "function(){return this.textContent}"))
    except CDPError as e: print("main-world resolve child ERR", e)
    child = Tab(c, same, sid)
    print("child-world resolve", await child.call(9, "function(){return this.textContent}"))
    print("child eval", await child.eval("[location.href, scrollX, scrollY]"))
    ax2 = (await S("Accessibility.getFullAXTree", {"frameId": same}))["nodes"]
    print("child ROOT", j(ax2[0]))
    s2 = await c.attach(cross)
    oop = Tab(c, cross, s2)
    print("oopif eval", await oop.eval("[location.href, scrollX, scrollY]"))
    # click the OOPIF button via main-session mouse at top coords: owner content origin + local quad
    q = (await oop.send("DOM.getContentQuads", {"backendNodeId": 3}))["quads"][0]
    org = await main.call(15, "function(){const r=this.getBoundingClientRect(),s=getComputedStyle(this);return [r.x+this.clientLeft+parseFloat(s.paddingLeft), r.y+this.clientTop+parseFloat(s.paddingTop)]}")
    x, y = org[0]+ (q[0]+q[2])/2, org[1]+(q[1]+q[5])/2
    print("org", org, "click at", x, y)
    print("main hit at that point", await S("DOM.getNodeForLocation", {"x": int(x), "y": int(y), "includeUserAgentShadowDOM": True, "ignorePointerEventsNone": False}))
    print("oopif hit at local", await oop.send("DOM.getNodeForLocation", {"x": int(x-org[0]), "y": int(y-org[1]), "includeUserAgentShadowDOM": True, "ignorePointerEventsNone": False}))
    await main.click_at(x, y)
    await asyncio.sleep(0.3)
    print("oopif status after click", await oop.eval("document.getElementById('status').textContent"))
    # type into oopif field: click field then keys on MAIN session
    q = (await oop.send("DOM.getContentQuads", {"backendNodeId": 1}))["quads"][0]
    await main.click_at(org[0]+(q[0]+q[2])/2, org[1]+(q[1]+q[5])/2)
    await main.type_text("hi")
    await asyncio.sleep(0.3)
    print("oopif status after type", await oop.eval("document.getElementById('status').textContent"))
    # in-process: click same-frame button at top coords from main-session quads
    q = (await S("DOM.getContentQuads", {"backendNodeId": 9}))["quads"][0]
    await main.click_at((q[0]+q[2])/2, (q[1]+q[5])/2)
    q = (await S("DOM.getContentQuads", {"backendNodeId": 3}))["quads"][0]
    await main.click_at((q[0]+q[2])/2, (q[1]+q[5])/2)
    await main.type_text("yo")
    await asyncio.sleep(0.3)
    print("same status", await child.eval("document.getElementById('status').textContent"))
    await c.close()
asyncio.run(main())
