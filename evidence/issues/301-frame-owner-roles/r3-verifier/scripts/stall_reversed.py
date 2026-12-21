"""Page-measured main-thread stall during one `abx text` (main vs branch) on pages with no frame: the page's own 10 ms
heartbeat records its longest gap; read and reset in the page's main world by this script between runs (verifier r1, #301; r3 verifier copy with the run order reversed, branch before main; ports changed by the rf1 coder; reused unchanged by the r3 verifier)."""
import asyncio, json, os, subprocess, sys, time, urllib.request
from abx.cdp import CDP
S, W = sys.argv[1], sys.argv[2]
SIDES = {"branch": f"{W}/abx", "main": f"{S}/main/abx"}  # r3 verifier: order reversed, branch first
env = {**os.environ, "ABX_PORT": "9343", "ABX_PROFILE": f"{S}/prof", "ABX_HOME": f"{S}/home-stall"}

def abx(proj, *a):
    t0 = time.time(); p = subprocess.run(["uv", "run", "-q", "--project", proj, "abx", *a], env=env, capture_output=True, text=True)
    return p.returncode, time.time() - t0

async def main():
    browser = json.load(urllib.request.urlopen("http://127.0.0.1:9343/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(browser)
    for page in sys.argv[3:]:
        abx(SIDES["branch"], "open", f"http://127.0.0.1:8792/{page}")
        await asyncio.sleep(2)
        tid = next(t["id"] for t in json.load(urllib.request.urlopen("http://127.0.0.1:9343/json/list"))
                   if t["type"] == "page" and page in t["url"])
        await cdp.send("Target.activateTarget", {"targetId": tid}); sid = await cdp.attach(tid)
        for t in json.load(urllib.request.urlopen("http://127.0.0.1:9343/json/list")):
            if t["type"] == "page" and t["id"] != tid: await cdp.send("Target.closeTarget", {"targetId": t["id"]})
        async def gap(reset=True):
            r = await cdp.send("Runtime.evaluate", {"expression": "(() => { const g = window.maxGap; window.maxGap = 0; return g; })()",
                                                   "returnByValue": True}, session_id=sid)
            return r["result"]["value"]
        for rnd in range(int(os.environ.get("ROUNDS", "3"))):
            for side, proj in SIDES.items():
                await asyncio.sleep(1.0); await gap()
                code, secs = abx(proj, "text")
                await asyncio.sleep(0.3)
                print(f"{page} round={rnd + 1} {side:6} abx text exit={code} secs={secs:.2f} page's longest heartbeat gap ms={await gap():.0f}")

asyncio.run(main())
