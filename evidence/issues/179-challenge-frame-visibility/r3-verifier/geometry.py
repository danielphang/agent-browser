"""#179 r3-verifier: what FRAMES_JS of the given abx tree measures for each page's captcha frames, with the page scroll,
and detect_challenge's verdict, in a headless throwaway Chrome (port 9395, scratch profile, 127.0.0.1 only, never 9222).
A local server must serve the www dir on 127.0.0.1:8794. Usage: uv run --project <abx tree>/abx python geometry.py <page>...
"""
import asyncio, json, subprocess, sys, tempfile, time, urllib.request
from abx.cdp import CDP
from abx.page import FRAMES_JS, Tab, detect_challenge

PORT, WEB = 9395, 8794
prof = tempfile.mkdtemp(prefix="abx179-r3geo-")
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}", "--no-first-run",
                           "--window-size=1200,800", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


async def main():
    for _ in range(75):
        try:
            ver = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))
            break
        except Exception:
            time.sleep(0.2)
    print("#", ver["Browser"])
    cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
    tid = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
    tab = Tab(cdp, tid, await cdp.attach(tid))
    for p in sys.argv[1:]:
        tab.ctx = None
        await tab.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/{p}"})
        await tab.settle(8)
        await asyncio.sleep(0.5)
        scroll = await tab.read("scrollY", None)
        frames = await tab.read(FRAMES_JS, [])
        print(f"{p:44} scrollY={scroll} FRAMES_JS={frames} detect_challenge={detect_challenge('', frames)!r}")
    await cdp.close()

try:
    asyncio.run(main())
finally:
    chrome.terminate()
