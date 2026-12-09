import asyncio, json, sys, urllib.request
from websockets.asyncio.client import connect
PORT, URL = int(sys.argv[1]), sys.argv[2]
async def main():
    tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
    ws_url = next(t for t in tabs if t["type"] == "page")["webSocketDebuggerUrl"]
    async with connect(ws_url, max_size=None) as ws:
        n = 0
        async def send(m, p=None):
            nonlocal n; n += 1; await ws.send(json.dumps({"id": n, "method": m, "params": p or {}}))
            while True:
                r = json.loads(await ws.recv())
                if r.get("id") == n: return r.get("result", r)
        async def ev(expr):
            return (await send("Runtime.evaluate", {"expression": expr, "returnByValue": True}))["result"].get("value")
        await send("Page.enable")
        for kind in ["number", "date", "time", "dtl", "month", "week", "range", "select", "button", "link", "text", "div", "ta"]:
            for focus in (True, False):
                await send("Page.navigate", {"url": URL}); await asyncio.sleep(0.8)
                await ev(f"document.getElementById('list').scrollTop = document.getElementById('{kind}').offsetTop - 100")
                await asyncio.sleep(0.2)
                if focus:
                    await ev(f"document.getElementById('{kind}').focus()")
                x, y = await ev(f"(r => [r.x + 30, r.y + r.height/2])(document.getElementById('{kind}').getBoundingClientRect())")
                before = await ev(f"[document.getElementById('{kind}').value ?? null, document.getElementById('list').scrollTop, document.activeElement.id]")
                await send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y})
                await asyncio.sleep(0.1)
                await send("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": x, "y": y, "deltaX": 0, "deltaY": 100})
                await asyncio.sleep(0.5)
                after = await ev(f"[document.getElementById('{kind}').value ?? null, document.getElementById('list').scrollTop, document.activeElement.id]")
                print(f"{kind:7} focused={focus!s:5} before={before} after={after} stepped={before[0] != after[0]} scrolled={before[1] != after[1]}")
asyncio.run(main())
