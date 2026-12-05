"""Spike: what does Chrome's AX tree say about the hit node behind an aria-modal / showModal dialog?"""
import asyncio, json, sys, subprocess, time, urllib.request
from websockets.asyncio.client import connect
PORT = 9341; SP = sys.argv[1]
def ver():
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1))
async def main():
    p = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
        f"--remote-debugging-port={PORT}", f"--user-data-dir={SP}/prof", "--no-first-run", "--window-size=1200,800"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try: v = ver(); break
        except OSError: time.sleep(0.2)
    print("# Chrome", v["Browser"])
    ws = await connect(v["webSocketDebuggerUrl"], max_size=None); n = [0]
    async def send(m, prm=None, sid=None):
        n[0] += 1; msg = {"id": n[0], "method": m, "params": prm or {}}
        if sid: msg["sessionId"] = sid
        await ws.send(json.dumps(msg))
        while True:
            r = json.loads(await ws.recv())
            if r.get("id") == n[0]: return r.get("result", r)
    for page in sys.argv[2:]:
        t = (await send("Target.createTarget", {"url": f"file://{SP}/pages/{page}.html"}))["targetId"]
        sid = (await send("Target.attachToTarget", {"targetId": t, "flatten": True}))["sessionId"]
        await asyncio.sleep(1.0)
        doc = await send("DOM.getDocument", {}, sid)
        q = await send("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#t"}, sid)
        box = (await send("DOM.getBoxModel", {"nodeId": q["nodeId"]}, sid))["model"]["content"]
        x, y = (box[0] + box[2]) / 2, (box[1] + box[5]) / 2
        hit = await send("DOM.getNodeForLocation", {"x": int(x), "y": int(y), "includeUserAgentShadowDOM": True, "ignorePointerEventsNone": False}, sid)
        desc = await send("DOM.describeNode", {"backendNodeId": hit["backendNodeId"]}, sid)
        nodes = (await send("Accessibility.getFullAXTree", {}, sid))["nodes"]
        print(f"\n=== {page}: hit backend={hit['backendNodeId']} <{desc['node']['localName']} {desc['node'].get('attributes')}>")
        for a in nodes:
            role = a.get("role", {}).get("value")
            if a.get("backendDOMNodeId") == hit["backendNodeId"] or role in ("dialog", "alertdialog") or role == "link":
                print(json.dumps({k: a.get(k) for k in ("backendDOMNodeId", "role", "name", "ignored", "ignoredReasons", "properties")}))
        await send("Target.closeTarget", {"targetId": t})
    p.terminate()
asyncio.run(main())
