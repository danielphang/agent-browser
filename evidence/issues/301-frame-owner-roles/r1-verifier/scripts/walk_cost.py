"""Time one OWNERS_JS walk and the branch's frame_owners on _many.html, in the abx isolated world (verifier, #301)."""
import asyncio, json, time, urllib.request
from abx.cdp import CDP
from abx.page import OWNERS_JS, Tab

async def main():
    targets = json.load(urllib.request.urlopen("http://127.0.0.1:9344/json/list"))
    page = next(t for t in targets if t["type"] == "page" and "_many.html" in t["url"])
    browser = json.load(urllib.request.urlopen("http://127.0.0.1:9344/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(browser)
    sid = await cdp.attach(page["id"])
    tree = await cdp.send("Page.getFrameTree", session_id=sid)
    ctx = (await cdp.send("Page.createIsolatedWorld", {"frameId": tree["frameTree"]["frame"]["id"], "worldName": "abx"},
                          session_id=sid))["executionContextId"]
    probe = f"(() => {{ const t = performance.now(), n = {OWNERS_JS}.length; return [n, performance.now() - t, document.getElementsByTagName('*').length]; }})()"
    for _ in range(5):
        r = await cdp.send("Runtime.evaluate", {"expression": probe, "contextId": ctx, "returnByValue": True}, session_id=sid)
        n, ms, els = r["result"]["value"]
        print(f"one OWNERS_JS walk in the page: owners={n} elements={els} ms={ms:.2f}")
    tab = Tab(cdp, page["id"], sid)
    for _ in range(3):
        t0 = time.perf_counter()
        owners = await tab.frame_owners()
        print(f"Tab.frame_owners (branch): owners with a frame={len(owners)} wall ms={(time.perf_counter() - t0) * 1000:.1f}")

asyncio.run(main())
