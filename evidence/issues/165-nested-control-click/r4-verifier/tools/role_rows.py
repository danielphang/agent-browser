"""#165 c2 coder: main 6d55cbd added gridcell, treeitem, menuitemcheckbox and menuitemradio to INTERACTIVE, which
COVER_JS reads as the roles of a separate control. This clicks, 10 times each with abx's own random points, a row of
gridcells, a parent tree item that holds its child items, and a menu item that holds a menuitemcheckbox, and prints
what abx said and where the page saw mousedown.

argv: <abx dir> <device scale factor>. Headless throwaway Chrome (temp profile, port 9343, data: pages, no network).
click_node, cover and press run as shipped; the element is found by id."""
import asyncio, base64, json, random, subprocess, sys, tempfile, time, urllib.request
sys.path.insert(0, sys.argv[1])
from abx import page  # noqa: E402
from abx.cdp import CDP  # noqa: E402
from abx.page import Tab, NotClickable  # noqa: E402

DPR = sys.argv[2]
LOG = ("<script>window.log=[];addEventListener('mousedown',e=>log.push(e.target.closest('[id]')?.id||e.target.localName),"
       "true)</script><style>body{margin:0;font:16px sans-serif}</style>")
PAGES = {
    "a row of gridcells, the row clicked":
        ("<div role=grid><div id=row role=row tabindex=0 style='display:flex;position:absolute;left:100px;top:100px'>"
         "<div id=c1 role=gridcell style='width:140px;padding:8px'>Invoice 42</div>"
         "<div id=c2 role=gridcell style='width:140px;padding:8px'>Dec 5</div>"
         "<div id=c3 role=gridcell style='width:140px;padding:8px'>$20</div></div></div>", "row"),
    "a parent tree item holding its child items, the parent clicked":
        ("<ul role=tree style='position:absolute;left:100px;top:100px;margin:0'><li id=parent role=treeitem "
         "aria-expanded=true style='list-style:none;width:300px'>Fruits<ul role=group>"
         "<li id=apple role=treeitem style='list-style:none'>Apple</li>"
         "<li id=pear role=treeitem style='list-style:none'>Pear</li></ul></li></ul>", "parent"),
    "a menu item holding a menuitemcheckbox, the item clicked":
        ("<div role=menu style='position:absolute;left:100px;top:100px'><div id=item role=menuitem "
         "style='width:300px;padding:8px'>View <span id=wrap role=menuitemcheckbox aria-checked=false "
         "style='display:inline-block;width:200px'>Word wrap</span></div></div>", "item"),
}


async def load(cdp, html):
    url = "data:text/html;base64," + base64.b64encode((LOG + html).encode()).decode()
    tid = (await cdp.send("Target.createTarget", {"url": url}))["targetId"]
    sid = (await cdp.send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
    time.sleep(0.8)
    tab = Tab(cdp, tid, sid)
    await tab.send("DOM.enable"); await tab.send("Page.enable")
    return tid, tab


async def main():
    prof = tempfile.mkdtemp(prefix="abx-c2-")
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               "--remote-debugging-port=9343", f"--user-data-dir={prof}", "--no-first-run",
                               f"--force-device-scale-factor={DPR}", "--window-size=1000,800", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                ver = json.load(urllib.request.urlopen("http://127.0.0.1:9343/json/version")); break
            except OSError:
                time.sleep(0.2)
        cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
        print(f"abx page.py={page.__file__} browser={ver['Browser']} dpr={DPR}")
        for name, (html, el) in PAGES.items():
            tid, tab = await load(cdp, html)
            doc = await tab.send("DOM.getDocument")
            nid = (await tab.send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#" + el}))["nodeId"]
            bid = (await tab.send("DOM.describeNode", {"nodeId": nid}))["node"]["backendNodeId"]
            results = []
            for seed in range(10):
                tab.rng = random.Random(seed)
                try:
                    await tab.click_node(bid)
                    results.append("ok")
                except NotClickable as e:
                    results.append(f"NotClickable: {e}")
            time.sleep(0.3)
            downs = (await tab.send("Runtime.evaluate", {"expression": "log", "returnByValue": True}))["result"]["value"]
            await cdp.send("Target.closeTarget", {"targetId": tid})
            print(f"{name}: abx said {sorted((r, results.count(r)) for r in set(results))}; mousedown on {downs}")
    finally:
        chrome.terminate(); chrome.wait()

asyncio.run(main())
