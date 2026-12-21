"""For each scratch page: FRAMES_SEEN_JS as main, the branch before rf1 and the branch after rf1 define it (non-empty =
text/wait read the AX tree), window.length and the page's child frames in Chrome's frame tree, all in the abx isolated
world (rf1 coder, #301; built on the r1 verifier's seen.py). argv: main page.py, pre-fix page.py, post-fix page.py, pages."""
import asyncio, json, sys, urllib.request
from abx.cdp import CDP


def seen_js(path):
    src = open(path).read()
    ns = {}
    exec(src[src.index("TEXT_JS = "):src.index("# Run on the element")], ns)  # the module-level JS constants only
    return ns["FRAMES_SEEN_JS"]


SIDES = dict(zip(("main", "pre", "post"), map(seen_js, sys.argv[1:4])))


async def main():
    cdp = await CDP.connect(json.load(urllib.request.urlopen("http://127.0.0.1:9346/json/version"))["webSocketDebuggerUrl"])
    for page in sys.argv[4:]:
        t = (await cdp.send("Target.createTarget", {"url": f"http://127.0.0.1:8785/{page}"}))["targetId"]
        sid = await cdp.attach(t)
        await asyncio.sleep(2.5)
        tree = (await cdp.send("Page.getFrameTree", session_id=sid))["frameTree"]
        ctx = (await cdp.send("Page.createIsolatedWorld", {"frameId": tree["frame"]["id"], "worldName": "abx"},
                              session_id=sid))["executionContextId"]

        async def ev(js):
            r = await cdp.send("Runtime.evaluate", {"expression": js, "contextId": ctx, "returnByValue": True},
                               session_id=sid)
            return r["result"].get("value", r.get("exceptionDetails", {}).get("text"))
        seen = {side: await ev(js) for side, js in SIDES.items()}
        print(f"{page}: FRAMES_SEEN_JS main={seen['main']!r} pre={seen['pre']!r} post={seen['post']!r} "
              f"window.length={await ev('window.length')} child frames in frame tree={len(tree.get('childFrames', []))}")
        await cdp.send("Target.closeTarget", {"targetId": t})

asyncio.run(main())
