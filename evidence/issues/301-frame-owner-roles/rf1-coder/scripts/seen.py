"""For each scratch page: FRAMES_SEEN_JS as main and as the branch define it (non-empty = text/wait read the AX tree),
the frames Chrome's frame tree has under the page, and one getFullAXTree's wall time (verifier r1, #301; ports changed by the rf1 coder)."""
import asyncio, json, sys, time, urllib.request
from abx.cdp import CDP
sys.path.insert(0, sys.argv[1]); import importlib.util
def consts(path):
    spec = importlib.util.spec_from_file_location("p", path); src = open(path).read()
    ns = {}
    exec(src[src.index("TEXT_JS = "):src.index("# Run on the element")], ns)  # the module-level JS constants only
    return ns["FRAMES_SEEN_JS"]
MAIN, BRANCH = consts(sys.argv[1]), consts(sys.argv[2])

async def main():
    browser = json.load(urllib.request.urlopen("http://127.0.0.1:9346/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(browser)
    for page in sys.argv[3:]:
        t = (await cdp.send("Target.createTarget", {"url": f"http://127.0.0.1:8785/{page}"}))["targetId"]
        sid = await cdp.attach(t)
        await asyncio.sleep(2.5)
        tree = (await cdp.send("Page.getFrameTree", session_id=sid))["frameTree"]
        ctx = (await cdp.send("Page.createIsolatedWorld", {"frameId": tree["frame"]["id"], "worldName": "abx"},
                              session_id=sid))["executionContextId"]
        seen = {}
        for side, js in (("main", MAIN), ("branch", BRANCH)):
            r = await cdp.send("Runtime.evaluate", {"expression": js, "contextId": ctx, "returnByValue": True}, session_id=sid)
            seen[side] = r["result"].get("value")
        t0 = time.perf_counter(); n = len((await cdp.send("Accessibility.getFullAXTree", session_id=sid))["nodes"])
        ax = (time.perf_counter() - t0) * 1000
        print(f"{page}: FRAMES_SEEN_JS main={seen['main']!r} branch={seen['branch']!r} child frames in frame tree="
              f"{len(tree.get('childFrames', []))} getFullAXTree nodes={n} ms={ax:.0f}")
        await cdp.send("Target.closeTarget", {"targetId": t})

asyncio.run(main())
