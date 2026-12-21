"""Does page script tell a frame-holding <object>/<embed> from a frameless one? (verifier, #301; for V1's suggested fix)"""
import asyncio, json, sys, urllib.request
from abx.cdp import CDP
JS = """[...document.querySelectorAll('object, embed')].map(e => `${e.localName} src=${(e.data || e.src || '').split('/').pop()} contentWindow=${e.contentWindow === undefined ? 'undefined' : e.contentWindow === null ? 'null' : 'window'} getSVGDocument=${typeof e.getSVGDocument}`).concat([`window.length=${window.length}`]).join('\\n')"""
async def main():
    cdp = await CDP.connect(json.load(urllib.request.urlopen("http://127.0.0.1:9344/json/version"))["webSocketDebuggerUrl"])
    for page in sys.argv[1:]:
        t = (await cdp.send("Target.createTarget", {"url": f"http://127.0.0.1:8790/{page}"}))["targetId"]
        sid = await cdp.attach(t); await asyncio.sleep(2.5)
        fid = (await cdp.send("Page.getFrameTree", session_id=sid))["frameTree"]["frame"]["id"]
        ctx = (await cdp.send("Page.createIsolatedWorld", {"frameId": fid, "worldName": "abx"}, session_id=sid))["executionContextId"]
        r = await cdp.send("Runtime.evaluate", {"expression": JS, "contextId": ctx, "returnByValue": True}, session_id=sid)
        print(f"## {page} (abx isolated world)\n{r['result'].get('value')}")
        await cdp.send("Target.closeTarget", {"targetId": t})
asyncio.run(main())
