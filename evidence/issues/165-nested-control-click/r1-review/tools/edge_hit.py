"""#165 r1 review: what DOM.getNodeForLocation returns at the whole pixel just past the visible viewport.

cover() now hit-tests ceil(x) and ceil(y) as well as floor. click_node accepts a point with 0 <= px < vw, so a point
in [vw-1, vw) or [vh-1, vh) makes cover() hit-test x = vw or y = vh. This asks headless throwaway Chrome (temp
profile, port 9361, a data: page, no network) what it hits there, on a page whose #tall element runs past the bottom
of the viewport, as an element straddling the fold does.
"""
import asyncio
import base64
import json
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, sys.argv[1])  # the worktree's abx/ folder, for abx.cdp
from abx.cdp import CDP, CDPError  # noqa: E402

HTML = ("<!doctype html><style>body{margin:0}#tall{position:absolute;left:0;top:0;width:100%;"
        "height:3000px;background:#cde}</style><div id=tall>tall</div>")
PAGE = "data:text/html;base64," + base64.b64encode(HTML.encode()).decode()
PAGE_HSCROLL = "data:text/html;base64," + base64.b64encode(HTML.replace("width:100%", "width:3000px").encode()).decode()


async def probe(cdp, sid, label, url):
    await cdp.send("Page.navigate", {"url": url}, session_id=sid)
    time.sleep(1)
    await cdp.send("DOM.getDocument", {}, session_id=sid)
    v = (await cdp.send("Page.getLayoutMetrics", session_id=sid))["cssVisualViewport"]
    vw, vh = v["clientWidth"], v["clientHeight"]
    print(f"{label}: cssVisualViewport clientWidth={vw} clientHeight={vh} pageX={v['pageX']} pageY={v['pageY']}")
    for x, y in [(10, vh - 1), (10, vh), (vw - 1, 10), (vw, 10)]:
        try:
            r = await cdp.send("DOM.getNodeForLocation", {"x": int(x), "y": int(y), "includeUserAgentShadowDOM": True,
                                                         "ignorePointerEventsNone": False}, session_id=sid)
            d = await cdp.send("DOM.describeNode", {"backendNodeId": r["backendNodeId"]}, session_id=sid)
            n = d["node"]
            print(f"  hit ({x}, {y}) -> {n['nodeName']} {dict(zip(n.get('attributes', [])[::2], n.get('attributes', [])[1::2]))}")
        except CDPError as e:
            print(f"  hit ({x}, {y}) -> CDPError {e}")


async def main():
    prof = tempfile.mkdtemp(prefix="abx-review-")
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               "--remote-debugging-port=9361", f"--user-data-dir={prof}", "--no-first-run",
                               "--window-size=1000,800", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                ver = json.load(urllib.request.urlopen("http://127.0.0.1:9361/json/version"))
                break
            except OSError:
                time.sleep(0.2)
        print("browser:", ver["Browser"])
        cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
        tid = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
        sid = (await cdp.send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
        await cdp.send("DOM.enable", session_id=sid)
        await probe(cdp, sid, "fold (tall element past the bottom)", PAGE)
        await probe(cdp, sid, "fold + horizontal scrollbar", PAGE_HSCROLL)
    finally:
        chrome.terminate()
        chrome.wait()


asyncio.run(main())
