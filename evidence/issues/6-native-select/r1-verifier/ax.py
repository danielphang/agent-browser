# Print combobox AX state (expanded) of the abx tab on the verifier's throwaway Chrome (port 9351). argv[1]: agent state json
import asyncio, json, sys
from pathlib import Path
from abx import chrome
from abx.cdp import CDP
from abx.page import Tab
async def main():
    st = json.loads(Path(sys.argv[1]).read_text())
    cdp = await CDP.connect(chrome.ws_url(9351))
    tab = Tab(cdp, st["targetId"], await cdp.attach(st["targetId"]))
    for n in (await tab.send("Accessibility.getFullAXTree"))["nodes"]:
        if n.get("role", {}).get("value") == "combobox":
            p = {q["name"]: q["value"].get("value") for q in n.get("properties", [])}
            print("AX combobox", n.get("name", {}).get("value"), "expanded=", p.get("expanded"), "value=", (n.get("value") or {}).get("value"))
    await cdp.close()
asyncio.run(main())
