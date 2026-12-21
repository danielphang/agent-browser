import asyncio, json, urllib.request
from abx.cdp import CDP
JS = """[...document.querySelectorAll('object, embed, iframe')].map(e => { let s; try { s = e.getSVGDocument ? String(e.getSVGDocument()) : 'no method'; } catch (x) { s = 'throws ' + x.name; }
  return `${e.id} ${e.localName} type=${e.type || ''} contentWindow=${e.contentWindow === undefined ? 'undefined' : e.contentWindow === null ? 'null' : 'window'} contentDocument=${e.contentDocument === undefined ? 'undefined' : String(e.contentDocument)} getSVGDocument()=${s}`; }).concat([`window.length=${window.length}`]).join('\\n')"""
async def main():
    cdp = await CDP.connect(json.load(urllib.request.urlopen("http://127.0.0.1:9346/json/version"))["webSocketDebuggerUrl"])
    t = (await cdp.send("Target.createTarget", {"url": "http://127.0.0.1:8785/_svgx.html"}))["targetId"]
    sid = await cdp.attach(t); await asyncio.sleep(2.5)
    fid = (await cdp.send("Page.getFrameTree", session_id=sid))["frameTree"]["frame"]["id"]
    ctx = (await cdp.send("Page.createIsolatedWorld", {"frameId": fid, "worldName": "abx"}, session_id=sid))["executionContextId"]
    r = await cdp.send("Runtime.evaluate", {"expression": JS, "contextId": ctx, "returnByValue": True}, session_id=sid)
    print(r["result"].get("value", r))
    await cdp.send("Target.closeTarget", {"targetId": t})
asyncio.run(main())
