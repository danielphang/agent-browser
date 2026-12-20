"""Scratch probe for #274: raw AX required/invalid/focused on required.html before and after a blocked submit."""
import asyncio, json, sys, urllib.request
from abx.cdp import CDP
from abx.page import Tab

PORT, URL = int(sys.argv[1]), sys.argv[2]

async def main():
    ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    tid = (await cdp.send("Target.createTarget", {"url": URL}))["targetId"]
    tab = Tab(cdp, tid, await cdp.attach(tid))
    await tab.settle()

    async def show(label):
        nodes = (await tab.send("Accessibility.getFullAXTree"))["nodes"]
        url, title = await tab.location()
        print(f"--- {label}: {url}")
        for n in nodes:
            role = n.get("role", {}).get("value")
            if role in ("textbox", "checkbox", "button"):
                props = {p["name"]: p["value"].get("value") for p in n.get("properties", [])}
                print(f"    {role} {n.get('name', {}).get('value')!r} value={n.get('value', {}).get('value')!r} "
                      f"required={props.get('required')} invalid={props.get('invalid')} focused={props.get('focused')}")
        return nodes

    nodes = await show("before submit")
    button = next(n["backendDOMNodeId"] for n in nodes if n.get("role", {}).get("value") == "button")
    await tab.click_node(button)
    await tab.settle(nav_s=1.5)
    await show("after clicking Book")
    await cdp.send("Target.closeTarget", {"targetId": tid})
    await cdp.close()

asyncio.run(main())
