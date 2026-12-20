"""#165 c2 coder copy of rvf1-coder/tools/edge_click.py: port 9345; the forced point is mapped through `page._shown`
when the abx under test has it (main since #181). Original: #165 rvf1 (R1): Tab.click_node at a point in the last pixel row or column that shows the element, main vs branch.

argv: <abx dir> <device scale factor>. Headless throwaway Chrome (temp profile, port 9345, data: pages, no network).
Each case loads a fresh page, forces the point by replacing human.click_point (the only thing changed; click_node,
cover and press run as shipped), and prints what click_node did and which element the page saw mousedown on. `raw`
presses the same point with Input.dispatchMouseEvent on a fresh load of the page: where Chrome lands a press there.
"""
import asyncio, base64, json, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, sys.argv[1])
from abx import human, page  # noqa: E402
from abx.cdp import CDP  # noqa: E402
from abx.page import Tab, NotClickable  # noqa: E402

DPR = sys.argv[2]
LOG = "<script>window.log=[];addEventListener('mousedown',e=>log.push(e.target.id||e.target.localName),true)</script>"
FOLD = "<style>body{margin:0}#t{position:absolute;left:100px;top:400px;width:300px;height:600px;background:#cde}</style>"
SCROLLED = ("<style>body{margin:0;height:5000px}#t{position:absolute;left:100px;top:1500px;width:300px;height:900px;"
            "background:#cde}</style>")
RIGHT = "<style>body{margin:0}#t{position:absolute;left:800px;top:100px;width:600px;height:300px;background:#cde}</style>"
BOX = ("<style>body{margin:0}#sc{position:absolute;left:100px;top:100px;width:300px;height:200.5px;overflow:auto;%s}"
       "#t{height:600px;background:#cde}</style><div id=sc><div id=t>t</div></div>")


def url(html):
    return "data:text/html;base64," + base64.b64encode((LOG + html).encode()).decode()


CASES = [  # name, html, scrollY, point(vw, vh, rect of #sc or None)
    ("fold, last row (vh - 0.5)", FOLD + "<div id=t>t</div>", 0, lambda vw, vh, sc: (250.0, vh - 0.5)),
    ("fold, page scrolled 1234, last row (vh - 0.382, full-precision fraction)", SCROLLED + "<div id=t>t</div>", 1234,
     lambda vw, vh, sc: (250.0, vh - 1 + 0.6180339887498949)),
    ("right edge, last column (vw - 0.5)", RIGHT + "<div id=t>t</div>", 0, lambda vw, vh, sc: (vw - 0.5, 250.0)),
    ("scroll container, bottom at a half pixel (300.5), point 300.2", BOX % "", 0,
     lambda vw, vh, sc: (200.0, sc["bottom"] - 0.3)),
    ("scroll container with a 2px border, last content row, 0.7 above the border", BOX % "border:2px solid #000", 0,
     lambda vw, vh, sc: (200.0, sc["inner"] - 0.7)),
    ("scroll container with a 2px border, last content row, 0.3 above the border", BOX % "border:2px solid #000", 0,
     lambda vw, vh, sc: (200.0, sc["inner"] - 0.3)),
    ("scroll container 200px high with a 2px border (whole-pixel edge), 0.7 above the border",
     (BOX % "border:2px solid #000").replace("200.5px", "200px"), 0, lambda vw, vh, sc: (200.0, sc["inner"] - 0.7)),
    ("scroll container 200px high with a 2px border (whole-pixel edge), 0.3 above the border",
     (BOX % "border:2px solid #000").replace("200.5px", "200px"), 0, lambda vw, vh, sc: (200.0, sc["inner"] - 0.3)),
    ("scroll container, content wider than it, last column before its vertical scrollbar, 0.3 left of it",
     (BOX % "").replace("height:600px;", "height:600px;width:900px;"), 0,
     lambda vw, vh, sc: (sc["right"] - 0.3, 200.0)),
    ("scroll container, content wider than it, a point on its vertical scrollbar (5 px in)",
     (BOX % "").replace("height:600px;", "height:600px;width:900px;"), 0,
     lambda vw, vh, sc: (sc["right"] + 5, 200.0)),
    ("scroll container, content wider than it, a point on its horizontal scrollbar (5 px in)",
     (BOX % "").replace("height:600px;", "height:600px;width:900px;"), 0,
     lambda vw, vh, sc: (200.0, sc["inner"] + 5)),
    ("scroll container, bottom at a half pixel (300.5), point 300.7: past its box, inside its client area (301)",
     BOX % "", 0, lambda vw, vh, sc: (200.0, sc["bottom"] + 0.2)),
    ("scroll container 300.5 wide with a 2px border, content wider than it, 0.3 left of its scrollbar",
     (BOX % "border:2px solid #000").replace("width:300px", "width:300.5px").replace("height:600px;",
                                                                                    "height:600px;width:900px;"),
     0, lambda vw, vh, sc: (sc["cright"] - 0.3, 200.0)),
    ("scroll container 300.5 wide with a 2px border, content wider than it, 0.2 right of where its scrollbar starts",
     (BOX % "border:2px solid #000").replace("width:300px", "width:300.5px").replace("height:600px;",
                                                                                    "height:600px;width:900px;"),
     0, lambda vw, vh, sc: (sc["cright"] + 0.2, 200.0)),
]
SC_JS = ("(()=>{const c=document.getElementById('sc');if(!c)return null;const r=c.getBoundingClientRect();"
         "return {bottom:r.bottom,inner:r.top+c.clientTop+c.clientHeight,right:r.left+c.clientLeft+c.clientWidth,"
         "cright:r.left+c.clientLeft+r.width-c.offsetWidth+c.clientWidth}})()")


async def load(cdp, html, scroll_y):
    tid = (await cdp.send("Target.createTarget", {"url": url(html)}))["targetId"]
    sid = (await cdp.send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
    time.sleep(0.8)
    tab = Tab(cdp, tid, sid)
    await tab.send("DOM.enable"); await tab.send("Page.enable")
    if scroll_y:
        await tab.send("Runtime.evaluate", {"expression": f"scrollTo(0, {scroll_y})"})
        time.sleep(0.3)
    return tid, tab


async def ev(tab, expr):
    return (await tab.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}))["result"].get("value")


async def main():
    prof = tempfile.mkdtemp(prefix="abx-rvf1-")
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               "--remote-debugging-port=9345", f"--user-data-dir={prof}", "--no-first-run",
                               f"--force-device-scale-factor={DPR}", "--window-size=1000,800", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                ver = json.load(urllib.request.urlopen("http://127.0.0.1:9345/json/version")); break
            except OSError:
                time.sleep(0.2)
        cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
        print(f"abx page.py={page.__file__} browser={ver['Browser']} dpr={DPR}")
        for name, html, scroll_y, at in CASES:
            tid, tab = await load(cdp, html, scroll_y)
            doc = await tab.send("DOM.getDocument")
            nid = (await tab.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#t"}))["nodeId"]
            bid = (await tab.send("DOM.describeNode", {"nodeId": nid}))["node"]["backendNodeId"]
            vw, vh, sx, sy = await tab.viewport()
            px, py = at(vw, vh, await ev(tab, SC_JS))
            x, y, w, h = await tab.box(bid)
            clips = await tab.clips(bid)
            ax, ay, aw, ah = x, y, w, h
            if hasattr(page, '_shown'):  # main since #181 draws the point from the part the clips show
                ax, ay, aw, ah = page._shown((x, y, w, h), await tab.cuts(bid), await tab.strip(bid, vw, vh))
            fraction = ((px - ax) / aw, (py - ay) / ah)
            human.click_point = lambda box, rng: fraction
            try:
                result = f"ok (returned {await tab.click_node(bid)})"
            except NotClickable as e:
                result = f"NotClickable: {e}"
            except Exception as e:
                result = f"EXCEPTION {type(e).__name__}: {e}"
            time.sleep(0.3)
            downs = await ev(tab, "log")
            await cdp.send("Target.closeTarget", {"targetId": tid})
            tid, raw = await load(cdp, html, scroll_y)
            for t in ("mousePressed", "mouseReleased"):
                await raw.send("Input.dispatchMouseEvent", {"type": t, "x": px, "y": py, "button": "left",
                                                            "buttons": 1 if t == "mousePressed" else 0, "clickCount": 1})
            time.sleep(0.3)
            raw_downs = await ev(raw, "log")
            await cdp.send("Target.closeTarget", {"targetId": tid})
            print(f"{name}: viewport={vw}x{vh} scrollY={sy} box={(x, y, w, h)} clips={clips} point=({px!r}, {py!r})")
            print(f"  abx click_node: {result}; mousedown on {downs}   | raw press at the point: mousedown on {raw_downs}")
    finally:
        chrome.terminate(); chrome.wait()

asyncio.run(main())
