"""#165 r1 review: Tab.click_node on an element that runs past the bottom of the viewport, at a point drawn inside
the last visible CSS pixel row (vh - 0.5). Same page, same point, main's and the branch's abx (argv[1] = its abx/ dir).
Headless throwaway Chrome (temp profile, port 9361, a data: page, no network). The point is forced by replacing
human.click_point, the only thing changed; click_node, cover and press run as shipped."""
import asyncio, base64, json, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, sys.argv[1])
from abx import human, page  # noqa: E402
from abx.cdp import CDP  # noqa: E402
from abx.page import Tab, NotClickable  # noqa: E402

HTML = ("<!doctype html><style>body{margin:0}#tall{position:absolute;left:100px;top:400px;width:300px;height:600px;"
        "background:#cde}</style><div id=tall onmousedown=\"window.downs=(window.downs||0)+1\">tall</div>")
URL = "data:text/html;base64," + base64.b64encode(HTML.encode()).decode()

async def main():
    prof = tempfile.mkdtemp(prefix="abx-review-")
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               "--remote-debugging-port=9361", f"--user-data-dir={prof}", "--no-first-run",
                               "--window-size=1000,800", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                ver = json.load(urllib.request.urlopen("http://127.0.0.1:9361/json/version")); break
            except OSError:
                time.sleep(0.2)
        cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
        tid = (await cdp.send("Target.createTarget", {"url": URL}))["targetId"]
        sid = (await cdp.send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
        time.sleep(1)
        tab = Tab(cdp, tid, sid)
        await tab.send("DOM.enable"); await tab.send("Page.enable")
        doc = await tab.send("DOM.getDocument")
        nid = (await tab.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#tall"}))["nodeId"]
        bid = (await tab.send("DOM.describeNode", {"nodeId": nid}))["node"]["backendNodeId"]
        vw, vh = (await tab.viewport())[:2]
        x, y, w, h = await tab.box(bid)
        fy = (vh - 0.5 - y) / h
        human.click_point = lambda box, rng: (0.5, fy)
        print(f"abx page.py={page.__file__} viewport={vw}x{vh} box={(x, y, w, h)} point=({x + w / 2}, {y + fy * h})")
        try:
            r = await tab.click_node(bid)
            print("click_node returned", r)
        except NotClickable as e:
            print("NotClickable:", e)
        except Exception as e:
            print("EXCEPTION:", type(e).__name__, e)
        time.sleep(0.5)
        d = await tab.send("Runtime.evaluate", {"expression": "window.downs||0", "returnByValue": True})
        print("mousedowns on #tall:", d["result"]["value"])
    finally:
        chrome.terminate(); chrome.wait()

asyncio.run(main())
