"""For each page: FRAMES_SEEN_JS as main and as the branch define it (non-empty = text/wait --text read the AX tree),
window.length, and the child frames in Chrome's frame tree (r2 verifier, #301; from the r1 verifier's seen.py).
usage: seen.py <main page.py> <branch page.py> <page>...   (headless Chrome on CDP 9343, server.py on 8792)"""
import asyncio, json, sys, urllib.request
from abx.cdp import CDP
def consts(path):
    src = open(path).read(); ns = {}
    exec(src[src.index("TEXT_JS = "):src.index("# Run on the element")], ns)  # the module-level JS constants only
    return ns["FRAMES_SEEN_JS"]
MAIN, BRANCH = consts(sys.argv[1]), consts(sys.argv[2])

async def main():
    cdp = await CDP.connect(json.load(urllib.request.urlopen("http://127.0.0.1:9343/json/version"))["webSocketDebuggerUrl"])
    for page in sys.argv[3:]:
        t = (await cdp.send("Target.createTarget", {"url": f"http://127.0.0.1:8792/{page}"}))["targetId"]
        sid = await cdp.attach(t)
        await asyncio.sleep(2.5)
        tree = (await cdp.send("Page.getFrameTree", session_id=sid))["frameTree"]
        ctx = (await cdp.send("Page.createIsolatedWorld", {"frameId": tree["frame"]["id"], "worldName": "abx"},
                              session_id=sid))["executionContextId"]
        out = {}
        for side, js in (("main", MAIN), ("branch", BRANCH), ("window.length", "window.length")):
            r = await cdp.send("Runtime.evaluate", {"expression": js, "contextId": ctx, "returnByValue": True}, session_id=sid)
            out[side] = r["result"].get("value", r.get("exceptionDetails"))
        print(f"{page}: FRAMES_SEEN_JS main={out['main']!r} branch={out['branch']!r} window.length={out['window.length']}"
              f" child frames in frame tree={len(tree.get('childFrames', []))}")
        await cdp.send("Target.closeTarget", {"targetId": t})

asyncio.run(main())
