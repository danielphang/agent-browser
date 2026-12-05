"""#106 spike: after Target.closeTarget of an adopted tab, when does the opener report visibilityState=visible?
Throwaway Chrome on 9335, local server on 8771. Polls in the same connection for 8 s, then reconnects and polls again."""
import asyncio, subprocess, sys, time, json, tempfile, os
from pathlib import Path
from abx import chrome
from abx.cdp import CDP
from abx.page import Tab

ROOT = Path(sys.argv[1]); PORT = 9335; BASE = "http://127.0.0.1:8771"
prof = Path(tempfile.mkdtemp(prefix="abx106-"))
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"), str(prof / "probe.jsonl"), "8771"])
t0 = time.monotonic()
def log(*a): print(f"{time.monotonic()-t0:6.2f}", *a, flush=True)

async def vis(cdp, tid):
    t = Tab(cdp, tid, await cdp.attach(tid))
    return await t.read("[document.visibilityState, document.hasFocus(), location.href]", None, 1)

async def main():
    url = chrome.ensure(PORT, prof / "profile")
    cdp = await CDP.connect(url)
    a = await chrome.create_agent_target(cdp.send)
    ta = Tab(cdp, a, await cdp.attach(a))
    await ta.send("Page.navigate", {"url": BASE + "/index.html?tag=spike"}); await asyncio.sleep(2)
    await ta.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
    before = (await cdp.send("Target.getTargets"))["targetInfos"]
    # open page2 like the link does: a trusted click is overkill here; use the link via keyboard? use window.open from isolated world is not trusted -> popup blocked. Click the link via Tab.
    nodes = (await ta.send("Accessibility.getFullAXTree"))["nodes"]
    bid = next(n["backendDOMNodeId"] for n in nodes if n.get("name", {}).get("value") == "Open page two")
    await ta.click_node(bid); await asyncio.sleep(2)
    after = (await cdp.send("Target.getTargets"))["targetInfos"]
    b = chrome.pick_new_tab(before, after, a)
    log("opened", b, "opener vis", await vis(cdp, a), "new vis", await vis(cdp, b))
    await cdp.send("Target.closeTarget", {"targetId": b}); log("closed")
    for _ in range(16):
        log("same conn opener", await vis(cdp, a)); await asyncio.sleep(0.5)
    await cdp.close(); log("disconnected")
    cdp = await CDP.connect(url)
    for _ in range(6):
        log("new conn opener", await vis(cdp, a)); await asyncio.sleep(0.5)
    await cdp.close()
try:
    asyncio.run(main())
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={prof}/profile"]); srv.terminate()
