import asyncio, json, subprocess, sys, time
sys.path.insert(0, "/Users/dphang/dev/agent-browser-wt/issue-9/abx")
from abx import chrome
from abx.cdp import CDP, CDPError
PORT=9337; WEB=8791
SP="/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/spike9"
def j(x): return json.dumps(x)[:1500]
async def main():
    url = chrome.ensure(PORT, SP+"/profile")
    c = await CDP.connect(url)
    tid = await chrome.create_agent_target(c.send)
    sid = await c.attach(tid)
    S = lambda m,p=None,s=sid: c.send(m,p,session_id=s)
    await S("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/frames.html"})
    await asyncio.sleep(2)
    t = (await c.send("Target.getTargets"))["targetInfos"]
    print("TARGETS", j([(x["type"], x["url"], x["targetId"][:8], x.get("parentFrameId","")[:8]) for x in t]))
    ft = await S("Page.getFrameTree")
    print("FRAMETREE", j(ft))
    ax = (await S("Accessibility.getFullAXTree"))["nodes"]
    print("MAIN AX", j([(n.get("role",{}).get("value"), n.get("name",{}).get("value"), n.get("backendDOMNodeId"), n.get("frameId","")[:8]) for n in ax if not n.get("ignored")]))
    for ch in ft["frameTree"].get("childFrames", []):
        fid = ch["frame"]["id"]
        try:
            a2 = (await S("Accessibility.getFullAXTree", {"frameId": fid}))["nodes"]
            print("CHILD AX", ch["frame"]["url"], j([(n.get("role",{}).get("value"), n.get("name",{}).get("value"), n.get("backendDOMNodeId")) for n in a2 if not n.get("ignored")]))
            for n in a2:
                if n.get("role",{}).get("value")=="button":
                    q = await S("DOM.getContentQuads", {"backendNodeId": n["backendDOMNodeId"]})
                    print("  QUADS in-proc via main session", q)
        except CDPError as e:
            print("CHILD AX ERR", ch["frame"]["url"], e)
    # OOPIF
    for x in t:
        if x["type"]=="iframe":
            s2 = await c.attach(x["targetId"])
            a3 = (await c.send("Accessibility.getFullAXTree", session_id=s2))["nodes"]
            print("OOPIF AX", x["url"], j([(n.get("role",{}).get("value"), n.get("name",{}).get("value"), n.get("backendDOMNodeId")) for n in a3 if not n.get("ignored")]))
            for n in a3:
                if n.get("role",{}).get("value")=="button":
                    q = await c.send("DOM.getContentQuads", {"backendNodeId": n["backendDOMNodeId"]}, session_id=s2)
                    print("  QUADS oopif", q)
                    lm = await c.send("Page.getLayoutMetrics", session_id=s2)
                    print("  LM oopif", j(lm))
            ft2 = await c.send("Page.getFrameTree", session_id=s2)
            print("  OOPIF frametree", j(ft2))
    # iframe element boxes in main
    doc = await S("Runtime.evaluate", {"expression": "JSON.stringify([...document.querySelectorAll('iframe')].map(f=>{const r=f.getBoundingClientRect();return [f.id,r.x,r.y,r.width,r.height,f.clientLeft,f.clientTop]}))", "returnByValue": True})
    print("IFRAME RECTS", doc["result"]["value"])
    for (x,y) in [(60,140),(60,330),(60,40)]:
        try:
            r = await S("DOM.getNodeForLocation", {"x":x,"y":y,"includeUserAgentShadowDOM":True,"ignorePointerEventsNone":False})
            print("HIT", (x,y), r)
        except CDPError as e: print("HIT ERR", e)
    await c.close()
asyncio.run(main())
