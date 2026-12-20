"""#165 c2 coder copy of rvf1-verifier/tools/frame_edge.py: port 9341; the forced point is mapped through
`page._shown` when the abx under test has it (main since #181). Original: #165 rvf1 verifier: R1's 'drop the pixel after the point past what shows it' inside an iframe whose own document
has classic scrollbars (the case the rvf1 coder left not-exercised). The element #t in a same-process srcdoc iframe
is wider and taller than the frame, so it runs under the frame's scrollbars. The point is just left of / above them.

argv: <abx dir> <device scale factor>. Headless throwaway Chrome (temp profile, port 9341, data: page, no network).
The frame Tab is built as abx's cli builds a same-process frame (parent=page tab, owner=<iframe> backend id, the
page's session). Point forced via human.click_point; click_node, clips, cover and press run as shipped. `raw` presses
the same point with Input.dispatchMouseEvent on a fresh load: where Chrome lands a press there."""
import asyncio, base64, html, json, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, sys.argv[1])
from abx import human, page  # noqa: E402
from abx.cdp import CDP  # noqa: E402
from abx.page import Tab, NotClickable  # noqa: E402

DPR = sys.argv[2]
INNER = ("<style>body{margin:0}#t{width:900px;height:600px;background:#cde}</style>"
         "<script>window.log=[];addEventListener('mousedown',e=>log.push(e.target.id||e.target.localName),true)</script>"
         "<div id=t>t</div>")
OUTER = ("<style>body{margin:0}iframe{position:absolute;left:100px;top:100px;width:300px;height:200px;border:0}</style>"
         f"<iframe id=f srcdoc=\"{html.escape(INNER)}\"></iframe>")
URL = "data:text/html;base64," + base64.b64encode(OUTER.encode()).decode()
FR = "document.getElementById('f').contentWindow"
CASES = [  # name, point(frame client w, h) in frame-local px
    ("0.3 left of the frame's vertical scrollbar", lambda cw, ch: (cw - 0.3, ch / 2)),
    ("0.3 above the frame's horizontal scrollbar", lambda cw, ch: (cw / 2, ch - 0.3)),
    ("0.7 left of the frame's vertical scrollbar", lambda cw, ch: (cw - 0.7, ch / 2)),
    ("middle of the frame (control)", lambda cw, ch: (cw / 2, ch / 2)),
]


async def ev(tab, expr):
    return (await tab.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}))["result"].get("value")


async def load(cdp):
    tid = (await cdp.send("Target.createTarget", {"url": URL}))["targetId"]
    sid = (await cdp.send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
    time.sleep(1.0)
    tab = Tab(cdp, tid, sid)
    await tab.send("DOM.enable"); await tab.send("Page.enable")
    return tid, tab


async def main():
    prof = tempfile.mkdtemp(prefix="abx-rvf1v-")
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               "--remote-debugging-port=9341", f"--user-data-dir={prof}", "--no-first-run",
                               f"--force-device-scale-factor={DPR}", "--window-size=1000,800", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                ver = json.load(urllib.request.urlopen("http://127.0.0.1:9341/json/version")); break
            except OSError:
                time.sleep(0.2)
        cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
        print(f"abx page.py={page.__file__} browser={ver['Browser']} dpr={DPR}")
        for name, at in CASES:
            tid, tab = await load(cdp)
            doc = await tab.send("DOM.getDocument", {"depth": -1, "pierce": True})
            ifr = doc["root"]["children"][-1]["children"][-1]["children"][0]  # html > body > iframe
            assert ifr["nodeName"] == "IFRAME", ifr["nodeName"]
            fid, owner = ifr["frameId"], ifr["backendNodeId"]
            t = next(n for n in ifr["contentDocument"]["children"][-1]["children"][-1]["children"]
                     if n.get("attributes", [None, None])[1:2] == ["t"])
            frame = Tab(cdp, fid, tab.sid, parent=tab, owner=owner)
            cw, ch = await ev(tab, f"[{FR}.document.documentElement.clientWidth,{FR}.document.documentElement.clientHeight]")
            lx, ly = at(cw, ch)
            ox, oy = await frame.origin()
            px, py = lx + ox, ly + oy
            x, y, w, h = await frame.box(t["backendNodeId"])
            clips = await frame.clips(t["backendNodeId"])
            ax, ay, aw, ah = x, y, w, h
            if hasattr(page, '_shown'):  # main since #181 draws the point from the part the clips show
                vw, vh = (await tab.viewport())[:2]
                ax, ay, aw, ah = page._shown((x, y, w, h), await frame.cuts(t['backendNodeId']), await frame.strip(t['backendNodeId'], vw, vh))
            fraction = ((px - ax) / aw, (py - ay) / ah)
            human.click_point = lambda box, rng: fraction
            try:
                result = f"ok (returned {await frame.click_node(t['backendNodeId'])})"
            except NotClickable as e:
                result = f"NotClickable: {e}"
            except Exception as e:
                result = f"EXCEPTION {type(e).__name__}: {e}"
            time.sleep(0.3)
            downs = await ev(tab, f"{FR}.log")
            await cdp.send("Target.closeTarget", {"targetId": tid})
            tid, raw = await load(cdp)
            for typ in ("mousePressed", "mouseReleased"):
                await raw.send("Input.dispatchMouseEvent", {"type": typ, "x": px, "y": py, "button": "left",
                                                            "buttons": 1 if typ == "mousePressed" else 0, "clickCount": 1})
            time.sleep(0.3)
            raw_downs = await ev(raw, f"{FR}.log")
            await cdp.send("Target.closeTarget", {"targetId": tid})
            print(f"{name}: frame client={cw}x{ch} origin={(ox, oy)} box={(x, y, w, h)} clips={clips} point=({px!r}, {py!r})")
            print(f"  abx click_node: {result}; mousedown in frame on {downs}   | raw press at the point: mousedown on {raw_downs}")
    finally:
        chrome.terminate(); chrome.wait()

asyncio.run(main())
