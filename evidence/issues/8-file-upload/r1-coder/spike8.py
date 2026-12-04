"""Spike for #8: on a throwaway Chrome, compare (A) DOM.setFileInputFiles with no click, and (B) a trusted click with
Page.setInterceptFileChooserDialog, with and without Page.enable. Prints what the page observed (window.UP)."""
import asyncio, json, sys
sys.path.insert(0, sys.argv[1])
from abx.cdp import CDP, CDPError
from abx import chrome
PORT, BASE, PROFILE, FILE = int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]

async def main():
    cdp = await CDP.connect(chrome.ensure(PORT, PROFILE))
    events = []
    orig_recv = cdp.ws.recv
    async def recv():
        m = await orig_recv(); j = json.loads(m)
        if "method" in j: events.append(j); print("EVENT", j["method"], json.dumps(j.get("params"))[:200])
        return m
    cdp.ws.recv = recv
    tid = await chrome.create_agent_target(cdp.send)
    sid = await cdp.attach(tid)
    S = lambda m, p=None, **k: cdp.send(m, p, session_id=sid, **k)
    async def ev(expr):
        ctx = (await S("Page.createIsolatedWorld", {"frameId": tid, "worldName": "spike"}))["executionContextId"]
        # main-world values: the isolated world cannot see window.UP, so read the DOM status line instead
        return (await S("Runtime.evaluate", {"expression": expr, "contextId": ctx, "returnByValue": True}))["result"].get("value")
    async def nav():
        await S("Page.navigate", {"url": BASE + "/upload.html?tag=spike"}); await asyncio.sleep(1.5)
    async def node(sel):
        ctx = (await S("Page.createIsolatedWorld", {"frameId": tid, "worldName": "spike"}))["executionContextId"]
        o = (await S("Runtime.evaluate", {"expression": f"document.querySelector({json.dumps(sel)})", "contextId": ctx}))["result"]
        return (await S("DOM.describeNode", {"objectId": o["objectId"]}))["node"]["backendNodeId"]
    async def click(sel):
        ctx = (await S("Page.createIsolatedWorld", {"frameId": tid, "worldName": "spike"}))["executionContextId"]
        r = (await S("Runtime.evaluate", {"expression": f"(r => [r.x+r.width/2, r.y+r.height/2])(document.querySelector({json.dumps(sel)}).getBoundingClientRect())", "contextId": ctx, "returnByValue": True}))["result"]["value"]
        for i in range(10):
            await S("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": r[0]-50+5*i, "y": r[1], "button": "none"})
        await S("Input.dispatchMouseEvent", {"type": "mousePressed", "x": r[0], "y": r[1], "button": "left", "buttons": 1, "clickCount": 1})
        await asyncio.sleep(0.08)
        await S("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": r[0], "y": r[1], "button": "left", "buttons": 0, "clickCount": 1})

    print("== A: DOM.setFileInputFiles on #plain, no click")
    await nav()
    await S("DOM.setFileInputFiles", {"files": [FILE], "backendNodeId": await node("#plain")})
    await asyncio.sleep(1.5); print("status:", await ev("document.getElementById('status').textContent"))

    print("== B4: Page.enable + intercept, trusted click on #plain")
    await nav(); events.clear()
    print("enable:", await S("Page.enable")); print("intercept:", await S("Page.setInterceptFileChooserDialog", {"enabled": True}))
    await click("#plain"); await asyncio.sleep(1.5)
    fc = [e for e in events if e["method"] == "Page.fileChooserOpened"]; print("fileChooserOpened:", fc)
    for e in fc:
        await S("DOM.setFileInputFiles", {"files": [FILE], "backendNodeId": e["params"]["backendNodeId"]})
    await asyncio.sleep(1.5); print("status:", await ev("document.getElementById('status').textContent"))
    print("== B5: Page.enable + intercept, button #pick -> hidden input.click()")
    await nav(); events.clear()
    await click("#pick"); await asyncio.sleep(1.5)
    fc = [e for e in events if e["method"] == "Page.fileChooserOpened"]; print("fileChooserOpened:", fc)
    for e in fc:
        await S("DOM.setFileInputFiles", {"files": [FILE, FILE.replace("hello", "second")], "backendNodeId": e["params"]["backendNodeId"]})
    await asyncio.sleep(1.5); print("status:", await ev("document.getElementById('status').textContent"))
    print("== B6: Page.disable then intercept still on? click #plain")
    await nav(); events.clear(); print("disable:", await S("Page.disable"))
    await click("#plain"); await asyncio.sleep(1.5); print("events:", [e["method"] for e in events])
    print("== B7: intercept off + Page.disable, page still fine")
    await S("Page.setInterceptFileChooserDialog", {"enabled": False})
    await cdp.close(); return
    print("== B1: intercept WITHOUT Page.enable, trusted click on #plain")
    await nav(); events.clear()
    try:
        print("intercept:", await S("Page.setInterceptFileChooserDialog", {"enabled": True}))
    except CDPError as e:
        print("intercept error:", e)
    await click("#plain"); await asyncio.sleep(1.5)
    print("fileChooserOpened events:", [e for e in events if e["method"] == "Page.fileChooserOpened"])
    for e in events:
        if e["method"] == "Page.fileChooserOpened":
            await S("DOM.setFileInputFiles", {"files": [FILE], "backendNodeId": e["params"]["backendNodeId"]})
    await asyncio.sleep(1.5); print("status:", await ev("document.getElementById('status').textContent"))

    print("== B2: same, via button that calls hidden input.click()")
    await nav(); events.clear()
    with __import__('contextlib').suppress(CDPError):
        await S("Page.setInterceptFileChooserDialog", {"enabled": True})
    await click("#pick"); await asyncio.sleep(1.5)
    for e in events:
        if e["method"] == "Page.fileChooserOpened":
            await S("DOM.setFileInputFiles", {"files": [FILE], "backendNodeId": e["params"]["backendNodeId"]})
    await asyncio.sleep(1.5); print("status:", await ev("document.getElementById('status').textContent"))
    print("== B3: click a button that opens nothing")
    events.clear(); await click("#noop"); await asyncio.sleep(1.0)
    print("events after noop:", [e["method"] for e in events])
    await cdp.close()

asyncio.run(main())
