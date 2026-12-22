"""Which DOM members a page can shadow by name, as seen from the page's own world and from the abx isolated world
(#353 rf1). usage: uv run --project <worktree>/abx python probe.py   (after `abx open` of shadow-probe.html on 9345)"""
import asyncio, json, urllib.request
from abx.cdp import CDP
from abx.page import Tab

PORT, WEB = 9345, 8786
EXPRS = {
    "document.host (img name=host)": "String(document.host)",
    "typeof document.querySelectorAll (img name=querySelectorAll)": "typeof document.querySelectorAll",
    "form.parentNode (input name=parentNode)": "String(document.getElementById('f').parentNode)",
    "form.shadowRoot (input name=shadowRoot)": "String(document.getElementById('f').shadowRoot)",
    "typeof form.querySelectorAll (input name=querySelectorAll)": "typeof document.getElementById('f').querySelectorAll",
    "Node.prototype parentNode getter on form": "String(Object.getOwnPropertyDescriptor(Node.prototype,'parentNode').get.call(document.getElementById('f')))",
    "Element.prototype shadowRoot getter on form": "String(Object.getOwnPropertyDescriptor(Element.prototype,'shadowRoot').get.call(document.getElementById('f')))",
}


async def main():
    tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=3))
    t = next(t for t in tabs if t["type"] == "page" and f":{WEB}/" in t["url"])
    cdp = await CDP.connect(t["webSocketDebuggerUrl"], timeout=5)
    tab = Tab(cdp, t["id"], None)
    for label, expr in EXPRS.items():
        page = (await cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}))["result"].get("value")
        abx = (await tab._world("Runtime.evaluate", {"expression": expr, "returnByValue": True}, "contextId"))
        print(f"{label}\n  page world: {page!r}\n  abx world:  {abx['result'].get('value')!r}"
              + (f"  exception: {abx['exceptionDetails']['exception'].get('description')}" if 'exceptionDetails' in abx else ""))
    await cdp.close()


asyncio.run(main())
