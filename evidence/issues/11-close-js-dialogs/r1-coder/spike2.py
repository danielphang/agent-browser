"""Spike #11 part 2: Page.enable BEFORE the dialog, in the session that causes it. Throwaway Chrome on 9341."""
import asyncio, json, sys, urllib.request
from websockets.asyncio.client import connect

PORT, WEB = 9341, 8781
URL = f"http://127.0.0.1:{WEB}/dialog.html?tag=spike2"


class C:
    def __init__(s, ws, auto=None): s.ws, s.i, s.events, s.auto = ws, 0, [], auto
    async def send(s, method, params=None, sid=None, timeout=5):
        s.i += 1; my = s.i; msg = {"id": my, "method": method, "params": params or {}}
        if sid: msg["sessionId"] = sid
        await s.ws.send(json.dumps(msg))
        try:
            async with asyncio.timeout(timeout):
                while True:
                    r = json.loads(await s.ws.recv())
                    if "method" in r:
                        s.events.append(r)
                        if "Dialog" in r["method"]:
                            print("   event:", r["method"], json.dumps(r.get("params")))
                            if r["method"] == "Page.javascriptDialogOpening" and s.auto is not None:
                                s.i += 1
                                p = dict(s.auto)
                                print("   -> fire-and-forget Page.handleJavaScriptDialog", p)
                                await s.ws.send(json.dumps({"id": s.i, "method": "Page.handleJavaScriptDialog", "params": p, "sessionId": r["sessionId"]}))
                    elif r.get("id") != my:
                        print("   (other response)", json.dumps(r)[:200])
                    if r.get("id") == my: return r.get("result", r.get("error"))
        except TimeoutError:
            return "TIMEOUT"


def ws():
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]


async def session(tid, auto=None):
    c = C(await connect(ws(), max_size=None), auto)
    sid = (await c.send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
    return c, sid


async def click(c, sid, x, y):
    for t, b in (("mouseMoved", 0), ("mousePressed", 1), ("mouseReleased", 0)):
        r = await c.send("Input.dispatchMouseEvent", {"type": t, "x": x, "y": y, "button": "left" if t != "mouseMoved" else "none",
                                                      "buttons": b, "clickCount": 1}, sid, timeout=4)
        print(f"   dispatchMouseEvent {t}: {r}")


async def value(c, sid, expr):
    r = await c.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}, sid, timeout=3)
    return r["result"]["value"] if isinstance(r, dict) and "result" in r else r


async def main():
    c = C(await connect(ws()))
    tid = (await c.send("Target.createTarget", {"url": URL, "newWindow": True, "focus": False}))["targetId"]
    await c.ws.close()
    await asyncio.sleep(2)
    cases = [("alert", {"accept": True}), ("confirm", {"accept": False}), ("confirm", {"accept": True}),
             ("prompt", {"accept": True}), ("prompt", {"accept": False}), ("prompt", {"accept": True, "promptText": "abx typed"})]
    for kind, auto in cases:
        print(f"\n=== {kind} with Page.enable first, auto={auto} ===")
        a, sa = await session(tid, auto)
        print("   Emulation.setFocusEmulationEnabled:", await a.send("Emulation.setFocusEmulationEnabled", {"enabled": True}, sa))
        print("   Page.enable:", await a.send("Page.enable", {}, sa))
        x, y = await value(a, sa, f"(r=>[r.x+r.width/2,r.y+r.height/2])(document.getElementById('{kind}btn').getBoundingClientRect())")
        await click(a, sa, x, y)
        print("   result:", await value(a, sa, "document.getElementById('result').value"))
        await a.ws.close()
        await asyncio.sleep(0.5)

    print("\n=== confirm with Page.enable, NOT handled, then session closes ===")
    a, sa = await session(tid, None)
    await a.send("Page.enable", {}, sa)
    await a.send("Runtime.evaluate", {"expression": "document.getElementById('result').value=''"}, sa)
    x, y = await value(a, sa, "(r=>[r.x+r.width/2,r.y+r.height/2])(document.getElementById('confirmbtn').getBoundingClientRect())")
    await click(a, sa, x, y)
    await a.ws.close()
    await asyncio.sleep(1)
    b, sb = await session(tid, None)
    print("   new session, evaluate result (TIMEOUT = dialog left open):", await value(b, sb, "document.getElementById('result').value"))
    print("   new session handle without enable:", await b.send("Page.handleJavaScriptDialog", {"accept": False}, sb))
    await b.ws.close()

asyncio.run(main())
