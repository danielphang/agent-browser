"""Spike #11: can a JS dialog be closed over CDP without Page.enable? Throwaway Chrome on 9341, local page on 8781."""
import asyncio, json, subprocess, sys, time, urllib.request
from websockets.asyncio.client import connect

PORT, WEB = 9341, 8781
PROFILE = sys.argv[1]
URL = f"http://127.0.0.1:{WEB}/dialog.html?tag=spike"


class C:
    def __init__(s, ws): s.ws, s.i, s.events = ws, 0, []
    async def send(s, method, params=None, sid=None, timeout=5):
        s.i += 1; msg = {"id": s.i, "method": method, "params": params or {}}
        if sid: msg["sessionId"] = sid
        await s.ws.send(json.dumps(msg))
        try:
            async with asyncio.timeout(timeout):
                while True:
                    r = json.loads(await s.ws.recv())
                    if "method" in r: s.events.append(r); print("   event:", r["method"], json.dumps(r.get("params"))[:200])
                    if r.get("id") == s.i: return r.get("result", r.get("error"))
        except TimeoutError:
            return "TIMEOUT"
    async def drain(s, secs):
        try:
            async with asyncio.timeout(secs):
                while True:
                    r = json.loads(await s.ws.recv())
                    if "method" in r: s.events.append(r); print("   event:", r["method"], json.dumps(r.get("params"))[:200])
        except TimeoutError: pass


def ws():
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]


async def session(tid):
    c = C(await connect(ws(), max_size=None))
    sid = (await c.send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
    return c, sid


async def click(c, sid, x, y):
    for t, b in (("mouseMoved", 0), ("mousePressed", 1), ("mouseReleased", 0)):
        r = await c.send("Input.dispatchMouseEvent", {"type": t, "x": x, "y": y, "button": "left" if t != "mouseMoved" else "none",
                                                      "buttons": b, "clickCount": 1}, sid, timeout=3)
        print(f"   dispatchMouseEvent {t}: {r}")


async def center(c, sid, eid):
    r = await c.send("Runtime.evaluate", {"expression": f"(r=>[r.x+r.width/2,r.y+r.height/2])(document.getElementById('{eid}').getBoundingClientRect())", "returnByValue": True}, sid)
    return r["result"]["value"]


async def main():
    c, _ = await session((await (C(await connect(ws())).send("Target.getTargets")))["targetInfos"][0]["targetId"])
    tid = (await c.send("Target.createTarget", {"url": URL, "newWindow": True, "focus": False}))["targetId"]
    await c.ws.close()
    await asyncio.sleep(2)
    for kind, act in (("alert", "accept"), ("confirm", "dismiss"), ("prompt", "accept")):
        print(f"\n=== {kind}: session A clicks the button (no Page.enable) ===")
        a, sa = await session(tid)
        x, y = await center(a, sa, kind + "btn")
        await click(a, sa, x, y)
        print("   Runtime.evaluate while open:", await a.send("Runtime.evaluate", {"expression": "1"}, sa, timeout=2))
        await a.ws.close()
        print("=== session B (new connection) ===")
        b, sb = await session(tid)
        print("   handleJavaScriptDialog WITHOUT Page.enable:", await b.send("Page.handleJavaScriptDialog", {"accept": act == "accept"}, sb))
        print("   Page.enable:", await b.send("Page.enable", {}, sb))
        await b.drain(1.0)
        params = {"accept": act == "accept"}
        if kind == "prompt": params["promptText"] = "abx typed"
        print(f"   handleJavaScriptDialog AFTER Page.enable ({params}):", await b.send("Page.handleJavaScriptDialog", params, sb))
        await asyncio.sleep(0.5)
        print("   result value:", await b.send("Runtime.evaluate", {"expression": "document.getElementById('result').value", "returnByValue": True}, sb))
        print("   Page.disable:", await b.send("Page.disable", {}, sb))
        await b.ws.close()
        await asyncio.sleep(1)

asyncio.run(main())
