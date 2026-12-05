import asyncio, json, sys
from pathlib import Path
from abx import chrome
from abx.cdp import CDP
from abx.page import Tab
async def main():
    st = json.loads(Path(sys.argv[1]).read_text())
    cdp = await CDP.connect(chrome.ws_url(9347))
    tid = st["targetId"]
    tab = Tab(cdp, tid, await cdp.attach(tid))
    nodes = (await tab.send("Accessibility.getFullAXTree"))["nodes"]
    for n in nodes:
        if n.get("role", {}).get("value") in ("combobox", "MenuListPopup"):
            print(n["role"]["value"], n.get("name", {}).get("value"), {p["name"]: p["value"].get("value") for p in n.get("properties", [])}, n.get("value"))
    await cdp.close()
asyncio.run(main())
