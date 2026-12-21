"""In-page time of one FRAMES_SEEN_JS evaluation as main and as the rf1 branch define it, in the abx isolated world,
interleaved, 30 times each (rf1 coder, #301). argv: main page.py, branch page.py, pages."""
import asyncio, json, statistics, sys, urllib.request
from abx.cdp import CDP


def seen_js(path):
    src = open(path).read()
    ns = {}
    exec(src[src.index("TEXT_JS = "):src.index("# Run on the element")], ns)
    return ns["FRAMES_SEEN_JS"]


SIDES = {"main": seen_js(sys.argv[1]), "branch": seen_js(sys.argv[2])}


async def main():
    cdp = await CDP.connect(json.load(urllib.request.urlopen("http://127.0.0.1:9346/json/version"))["webSocketDebuggerUrl"])
    for page in sys.argv[3:]:
        t = (await cdp.send("Target.createTarget", {"url": f"http://127.0.0.1:8785/{page}"}))["targetId"]
        sid = await cdp.attach(t)
        await asyncio.sleep(2.5)
        fid = (await cdp.send("Page.getFrameTree", session_id=sid))["frameTree"]["frame"]["id"]
        ctx = (await cdp.send("Page.createIsolatedWorld", {"frameId": fid, "worldName": "abx"}, session_id=sid))["executionContextId"]
        ms = {side: [] for side in SIDES}
        for _ in range(30):
            for side, js in SIDES.items():
                r = await cdp.send("Runtime.evaluate", {"expression": f"(() => {{ const t = performance.now(); {js}; return performance.now() - t; }})()",
                                                       "contextId": ctx, "returnByValue": True}, session_id=sid)
                ms[side].append(r["result"]["value"])
        els = (await cdp.send("Runtime.evaluate", {"expression": "document.getElementsByTagName('*').length", "contextId": ctx,
                                                  "returnByValue": True}, session_id=sid))["result"]["value"]
        for side, v in ms.items():
            print(f"{page} elements={els} {side:6} FRAMES_SEEN_JS ms: median={statistics.median(v):.1f} max={max(v):.1f} min={min(v):.1f}")
        await cdp.send("Target.closeTarget", {"targetId": t})

asyncio.run(main())
