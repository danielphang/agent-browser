import asyncio, json, sys
from pathlib import Path
from abx import chrome, human
from abx.cdp import CDP
from abx.page import Tab
async def main():
    st = json.loads(Path(sys.argv[1]).read_text())
    cdp = await CDP.connect(chrome.ws_url(9347))
    tid = st["targetId"]
    tab = Tab(cdp, tid, await cdp.attach(tid))
    await tab.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
    for ch in sys.argv[2]:
        await tab.keys(human.char_key_events(ch))
        await asyncio.sleep(0.1)
    print(await tab.eval("[document.activeElement.id, document.getElementById('size').value]"))
    await cdp.close()
asyncio.run(main())
