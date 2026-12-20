"""Raw AX `invalid`/`required` of every named field on a local page, read with the same getFullAXTree call abx uses.
usage: python ax-raw.py <cdp port of a throwaway Chrome> <url>"""
import asyncio, json, sys, urllib.request
from abx.cdp import CDP
from abx.page import Tab

PORT, URL = int(sys.argv[1]), sys.argv[2]
assert PORT not in (9222, 9333, 9334)


async def main():
    ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    print("browser:", (await cdp.send("Browser.getVersion"))["product"])
    tid = (await cdp.send("Target.createTarget", {"url": URL}))["targetId"]
    tab = Tab(cdp, tid, await cdp.attach(tid))
    await tab.settle()
    for n in (await tab.send("Accessibility.getFullAXTree"))["nodes"]:
        props = {p["name"]: p["value"].get("value") for p in n.get("properties", [])}
        if "invalid" in props or "required" in props:
            print(f"{n['role']['value']:10} {n.get('name', {}).get('value')!r:14} invalid={props.get('invalid')!r} "
                  f"required={props.get('required')!r}")
    await cdp.send("Target.closeTarget", {"targetId": tid})
    await cdp.close()

asyncio.run(main())
