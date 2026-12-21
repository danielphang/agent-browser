"""#327 r1 verifier (not shipped): print scrollY, compatMode and scrollingElement of the 9343 tab whose URL ends with
argv[1]."""
import asyncio, json, sys, urllib.request
from abx.cdp import CDP

async def main():
    tabs = json.load(urllib.request.urlopen("http://127.0.0.1:9343/json/list", timeout=5))
    t = next(t for t in tabs if t["type"] == "page" and t["url"].endswith(sys.argv[1]))
    c = await CDP.connect(t["webSocketDebuggerUrl"])
    r = await c.send("Runtime.evaluate", {"returnByValue": True, "expression":
        "[scrollY, document.compatMode, document.scrollingElement && document.scrollingElement.localName]"})
    print("state: scrollY=%s compatMode=%s scrollingElement=%s" % tuple(r["result"].get("value") or ["?"] * 3))

asyncio.run(main())
