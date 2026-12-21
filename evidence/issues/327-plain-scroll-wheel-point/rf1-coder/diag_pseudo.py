"""#327 rf1 coder diagnosis (not shipped code): what DOM.getNodeForLocation returns over generated content (::before on
pseudo.html, ::backdrop on dialog.html and shadowmodal.html?dialog), and which CSSPseudoElement members name the element
it belongs to, as Runtime.callFunctionOn sees `this` in an isolated world. Chrome 9344, server 8794 (up.sh).
Usage: uv run --project <wt>/abx python diag_pseudo.py"""
import asyncio, json, urllib.request
from abx.cdp import CDP

FN = """function () {
  const own = this instanceof Node ? null : this.element;
  return [Object.prototype.toString.call(this), this instanceof Node, this.type ?? null,
          own ? own.localName + (own.id ? '#' + own.id : '') : null,
          this.parent ? Object.prototype.toString.call(this.parent) : null,
          own ? getComputedStyle(own, this.type).position : null];
}"""


async def main():
    for page, points in [("pseudo.html", [(600, 300), (600, 20)]),
                         ("dialog.html", [(60, 400), (600, 400)]),
                         ("shadowmodal.html?dialog", [(60, 400), (600, 400)])]:
        req = urllib.request.Request(f"http://127.0.0.1:9344/json/new?http://127.0.0.1:8794/{page}", method="PUT")
        t = await asyncio.to_thread(lambda: json.load(urllib.request.urlopen(req, timeout=5)))
        c = await CDP.connect(t["webSocketDebuggerUrl"])
        await asyncio.sleep(1.5)
        ctx = (await c.send("Page.createIsolatedWorld", {"frameId": t["id"], "worldName": "abx"}))["executionContextId"]
        for x, y in points:
            r = await c.send("DOM.getNodeForLocation", {"x": x, "y": y, "includeUserAgentShadowDOM": True,
                                                        "ignorePointerEventsNone": False})
            o = (await c.send("DOM.resolveNode", {"backendNodeId": r["backendNodeId"], "executionContextId": ctx}))
            f = await c.send("Runtime.callFunctionOn", {"objectId": o["object"]["objectId"], "returnByValue": True,
                                                        "functionDeclaration": FN})
            print(f"{page} ({x},{y}) className={o['object'].get('className')} "
                  f"[toString, instanceof Node, type, element, parent, position]={f['result'].get('value')}")
        await c.close()
        await asyncio.to_thread(lambda: urllib.request.urlopen(f"http://127.0.0.1:9344/json/close/{t['id']}", timeout=5))

asyncio.run(main())
