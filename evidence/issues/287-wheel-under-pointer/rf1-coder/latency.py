"""How soon after one wheel step does the page's scroll (and a far element's box) show the move? Throwaway headless
Chrome on 9394, local page server on 8844 over $S/www. Prints ms after Input.dispatchMouseEvent returned -> pageY, box y."""
import asyncio, json, subprocess, sys, time, urllib.request, signal, shutil
from abx.cdp import CDP
S = sys.argv[1]; SIZE = sys.argv[2] if len(sys.argv) > 2 else "1200,800"
shutil.rmtree(f"{S}/exp/prof", ignore_errors=True)
srv = subprocess.Popen([sys.executable, sys.argv[3], f"{S}/www", f"{S}/exp/probe.jsonl", "8844"])
ch = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                       "--remote-debugging-port=9394", f"--user-data-dir={S}/exp/prof", f"--window-size={SIZE}",
                       "--no-first-run", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)

async def main():
    ws = json.load(urllib.request.urlopen("http://127.0.0.1:9394/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    tid = next(t["targetId"] for t in (await cdp.send("Target.getTargets"))["targetInfos"] if t["type"] == "page")
    sid = await cdp.attach(tid)
    s = lambda m, p=None: cdp.send(m, p, session_id=sid)
    for page, sel, dy in (("far.html", "#go", 100), ("far.html", "#go", 80), ("map.html", "#allstores", 100),
                          ("bodyscroll.html", "#go", 100)):
        await s("Page.navigate", {"url": f"http://127.0.0.1:8844/{page}"})
        await asyncio.sleep(1.5)
        doc = await s("DOM.getDocument")
        nid = (await s("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": sel}))["nodeId"]
        async def box():
            q = (await s("DOM.getContentQuads", {"nodeId": nid}))["quads"][0]
            return round(q[1], 1)
        async def py():
            return round((await s("Page.getLayoutMetrics"))["cssVisualViewport"]["pageY"], 1)
        x, y = 600, 600 if page == "map.html" else 400
        await s("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y, "button": "none"})
        await asyncio.sleep(0.3)
        b0, p0 = await box(), await py()
        t0 = time.monotonic()
        await s("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": x, "y": y, "deltaX": 0, "deltaY": dy})
        t1 = time.monotonic()
        rows = []
        while time.monotonic() - t1 < 0.25:
            rows.append((round((time.monotonic() - t1) * 1000), await py(), await box()))
            await asyncio.sleep(0.01)
        print(f"{page} dy={dy} dispatch took {round((t1 - t0) * 1000)} ms; before pageY={p0} box={b0}")
        print("  ms,pageY,boxY:", " ".join(f"{a},{b},{c}" for a, b, c in rows[:: max(1, len(rows) // 14)]))
        first = next((a for a, b, c in rows if c != b0), None)
        print(f"  first ms the box moved: {first}")
    await cdp.close()
try:
    asyncio.run(main())
finally:
    ch.send_signal(signal.SIGTERM); ch.wait(10); srv.terminate()
