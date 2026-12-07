"""#179 r2-verifier: what the branch's FRAMES_JS measures for the cbfixed.html captcha frame, next to the page scroll and
the frame's box in viewport coordinates, in a headless throwaway Chrome (port 9388, scratch profile, 127.0.0.1 only).
A local server must serve the www dir on 127.0.0.1:8788. Usage: uv run --project <abx tree>/abx python geometry.py <page>...
"""
import asyncio, json, subprocess, sys, tempfile, time, urllib.request
from abx.cdp import CDP
from abx.page import FRAMES_JS, Tab, detect_challenge

PORT, WEB = 9388, 8788
prof = tempfile.mkdtemp(prefix="abx179-r2geo-")
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}", "--no-first-run",
                           "--window-size=1200,800", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


async def main():
    for _ in range(75):
        try:
            ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
            break
        except Exception:
            time.sleep(0.2)
    cdp = await CDP.connect(ws)
    tid = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
    tab = Tab(cdp, tid, await cdp.attach(tid))
    for p in sys.argv[1:]:
        tab.ctx = None
        await tab.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/{p}"})
        await tab.settle(8)
        await asyncio.sleep(0.5)
        scroll, rect = await tab.read("[scrollY, (r => [r.top, r.bottom])(document.querySelector('iframe')"
                                      ".getBoundingClientRect())]", [None, None])
        frames = await tab.read(FRAMES_JS, [])
        print(f"{p:36} scrollY={scroll} iframe viewport top/bottom={rect} FRAMES_JS={frames} "
              f"detect_challenge={detect_challenge('', frames)}")
    await cdp.close()

try:
    asyncio.run(main())
finally:
    chrome.terminate()
