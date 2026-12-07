"""#179 rf2-coder: load each local page in a headless throwaway Chrome (scratch profile, 127.0.0.1 only, never 9222) and
print the JSON the page writes to document.title. Usage: uv run --project abx python proto.py <cdp port> <web port> <page>..."""
import asyncio, json, subprocess, sys, tempfile, time, urllib.request
from abx.cdp import CDP
from abx.page import Tab
PORT = int(sys.argv[1]); WEB = int(sys.argv[2]); pages = sys.argv[3:]
prof = tempfile.mkdtemp(prefix="abx179-rf2proto-")
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
    f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}", "--no-first-run", "--window-size=1200,800", "about:blank"],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
async def main():
    for _ in range(75):
        try:
            ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]; break
        except Exception: time.sleep(0.2)
    cdp = await CDP.connect(ws)
    tid = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
    tab = Tab(cdp, tid, await cdp.attach(tid))
    for p in pages:
        tab.ctx = None
        await tab.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/{p}"})
        await tab.settle(8); await asyncio.sleep(0.5)
        print(p, await tab.read("document.title", None))
    await cdp.close()
try: asyncio.run(main())
finally: chrome.terminate()
