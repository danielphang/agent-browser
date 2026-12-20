"""#165 c2 coder copy of rvf1-verifier/tools/clip_shapes.py: port 9342; the forced point is mapped through
`page._shown` when the abx under test has it (main since #181). Original: #165 rvf1 verifier: the fix wave's SCROLLER_JS change (clip = the scroll container's client area, clientWidth/Height)
on scroll containers whose layout size differs from their drawn size or whose scrollbar sits on the left.

argv: <abx dir> <device scale factor>. Headless throwaway Chrome (temp profile, port 9342, data: pages, no network).
Each case loads a fresh page, forces the point by replacing human.click_point (click_node, cover, clips and press run
as shipped), and prints what click_node did and where the page saw mousedown; `raw` presses the same point with
Input.dispatchMouseEvent on a fresh load: where Chrome lands a press there. Points are in the drawn content area."""
import asyncio, base64, json, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, sys.argv[1])
from abx import human, page  # noqa: E402
from abx.cdp import CDP  # noqa: E402
from abx.page import Tab, NotClickable  # noqa: E402

DPR = sys.argv[2]
LOG = "<script>window.log=[];addEventListener('mousedown',e=>log.push(e.target.id||e.target.localName),true)</script>"
BOX = ("<style>body{margin:0}#sc{position:absolute;left:100px;top:100px;width:300px;height:200px;overflow:auto;%s}"
       "#t{height:600px;width:900px;background:#cde}</style><div id=sc><div id=t>t</div></div>")
# drawn client area of #sc in page viewport px: box rect scaled by drawn/layout size
SC_JS = ("(()=>{const c=document.getElementById('sc');const r=c.getBoundingClientRect();const k=r.width/c.offsetWidth;"
         "return {x:r.left+c.clientLeft*k,y:r.top+c.clientTop*k,w:c.clientWidth*k,h:c.clientHeight*k,k:k,"
         "cl:c.clientLeft,cw:c.clientWidth,ow:c.offsetWidth,rw:r.width}})()")
CASES = [  # name, style on #sc, point(sc) in page viewport px
    ("transform: scale(1.5) from top left, point at 80%/50% of the drawn client area", "transform:scale(1.5);transform-origin:0 0",
     lambda s: (s["x"] + 0.8 * s["w"], s["y"] + 0.5 * s["h"])),
    ("transform: scale(1.5), point at 50%/80% of the drawn client area", "transform:scale(1.5);transform-origin:0 0",
     lambda s: (s["x"] + 0.5 * s["w"], s["y"] + 0.8 * s["h"])),
    ("zoom: 1.5, point at 80%/50% of the drawn client area", "zoom:1.5", lambda s: (s["x"] + 0.8 * s["w"], s["y"] + 0.5 * s["h"])),
    ("zoom: 1.5, point at 50%/80% of the drawn client area", "zoom:1.5", lambda s: (s["x"] + 0.5 * s["w"], s["y"] + 0.8 * s["h"])),
    ("transform: scale(0.5), point at 80%/80% of the drawn client area", "transform:scale(0.5);transform-origin:0 0",
     lambda s: (s["x"] + 0.8 * s["w"], s["y"] + 0.8 * s["h"])),
    ("direction: rtl (scrollbar on the left), point 0.3 right of the scrollbar", "direction:rtl",
     lambda s: (s["x"] + 0.3, s["y"] + 0.5 * s["h"])),
    ("direction: rtl, point at 50%/50%", "direction:rtl", lambda s: (s["x"] + 0.5 * s["w"], s["y"] + 0.5 * s["h"])),
    ("plain, point at 50%/50% (control)", "", lambda s: (s["x"] + 0.5 * s["w"], s["y"] + 0.5 * s["h"])),
    ("an ancestor zoomed: body{zoom:1.25}, plain #sc, point at 80%/50%", "BODY:zoom:1.25",
     lambda s: (s["x"] + 0.8 * s["w"], s["y"] + 0.5 * s["h"])),
    ("an ancestor scaled: a wrapper with transform: scale(1.25), plain #sc, point at 80%/50%", "WRAP:transform:scale(1.25);transform-origin:0 0",
     lambda s: (s["x"] + 0.8 * s["w"], s["y"] + 0.5 * s["h"])),
]


def page_html(style):
    if style.startswith("BODY:"):
        return (BOX % "").replace("body{margin:0}", "body{margin:0;%s}" % style[5:])
    if style.startswith("WRAP:"):
        return (BOX % "").replace("<div id=sc>", "<div style='%s'><div id=sc>" % style[5:]).replace("</div></div>", "</div></div></div>")
    return BOX % style


def url(html):
    return "data:text/html;base64," + base64.b64encode((LOG + html).encode()).decode()


async def load(cdp, html):
    tid = (await cdp.send("Target.createTarget", {"url": url(html)}))["targetId"]
    sid = (await cdp.send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
    time.sleep(0.8)
    tab = Tab(cdp, tid, sid)
    await tab.send("DOM.enable"); await tab.send("Page.enable")
    return tid, tab


async def ev(tab, expr):
    return (await tab.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}))["result"].get("value")


async def main():
    prof = tempfile.mkdtemp(prefix="abx-rvf1v-")
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               "--remote-debugging-port=9342", f"--user-data-dir={prof}", "--no-first-run",
                               f"--force-device-scale-factor={DPR}", "--window-size=1000,800", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                ver = json.load(urllib.request.urlopen("http://127.0.0.1:9342/json/version")); break
            except OSError:
                time.sleep(0.2)
        cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
        print(f"abx page.py={page.__file__} browser={ver['Browser']} dpr={DPR}")
        for name, style, at in CASES:
            html = page_html(style)
            tid, tab = await load(cdp, html)
            doc = await tab.send("DOM.getDocument")
            nid = (await tab.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#t"}))["nodeId"]
            bid = (await tab.send("DOM.describeNode", {"nodeId": nid}))["node"]["backendNodeId"]
            s = await ev(tab, SC_JS)
            px, py = at(s)
            x, y, w, h = await tab.box(bid)
            clips = await tab.clips(bid)
            ax, ay, aw, ah = x, y, w, h
            if hasattr(page, '_shown'):  # main since #181 draws the point from the part the clips show
                vw, vh = (await tab.viewport())[:2]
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
            tid, raw = await load(cdp, html)
            for t in ("mousePressed", "mouseReleased"):
                await raw.send("Input.dispatchMouseEvent", {"type": t, "x": px, "y": py, "button": "left",
                                                            "buttons": 1 if t == "mousePressed" else 0, "clickCount": 1})
            time.sleep(0.3)
            raw_downs = await ev(raw, "log")
            await cdp.send("Target.closeTarget", {"targetId": tid})
            print(f"{name}: sc={s} box={(x, y, w, h)} clips={clips} point=({px!r}, {py!r})")
            print(f"  abx click_node: {result}; mousedown on {downs}   | raw press at the point: mousedown on {raw_downs}")
    finally:
        chrome.terminate(); chrome.wait()

asyncio.run(main())
