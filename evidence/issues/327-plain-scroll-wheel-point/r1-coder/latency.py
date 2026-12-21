"""Time one `_wheel_point` sample (hit_at + WHEEL_JS call) on bigpanel.html in the throwaway headless Chrome on 9342."""
import asyncio, json, sys, time, urllib.request
sys.path.insert(0, sys.argv[1])
from abx.cdp import CDP
from abx.page import Tab, WHEEL_JS

async def main():
    targets = json.load(urllib.request.urlopen("http://127.0.0.1:9342/json/list"))
    t = next(x for x in targets if x["type"] == "page")
    ver = json.load(urllib.request.urlopen("http://127.0.0.1:9342/json/version"))
    cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
    sid = await cdp.attach(t["id"])
    tab = Tab(cdp, t["id"], sid)
    await tab.send("Page.navigate", {"url": "http://127.0.0.1:8790/bigpanel.html?tag=lat"})
    await asyncio.sleep(1.5)
    tt = {"value": None}
    print("viewport", await tab.viewport(), "url", await tab.eval("location.href"))
    for n in (20, 100):
        t0 = time.perf_counter()
        for i in range(n):
            node, frame = await tab.hit_at(1000, 20 + (i * 7) % 680)
            await tab.call(node, WHEEL_JS, tt)
        dt = time.perf_counter() - t0
        print(f"{n} samples: {dt*1000:.1f} ms total, {dt*1000/n:.2f} ms per sample")
    print("WHEEL_JS over the panel:", await tab.call((await tab.hit_at(400, 300))[0], WHEEL_JS, tt))
    print("WHEEL_JS right of the panel:", await tab.call((await tab.hit_at(1000, 300))[0], WHEEL_JS, tt))
    await cdp.close()

asyncio.run(main())
