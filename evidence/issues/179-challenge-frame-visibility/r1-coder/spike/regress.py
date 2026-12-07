"""#179 main-vs-branch: Tab.challenge() of whichever abx this runs under, on every local stand-in variant, in a
headless throwaway Chrome (no network beyond 127.0.0.1/localhost). Counts the AX reads and DOM.describeNode calls
each look makes. Usage, from the worktree root:
    uv run --project <abx tree>/abx python <this file> <www dir> <label>
<www dir>: stealth-check/www plus this folder's www/ (badge-*.html, big.html) copied into one folder."""
import asyncio, functools, http.server, json, os, subprocess, sys, tempfile, threading, time, urllib.request
from abx.cdp import CDP
from abx.page import Tab

WWW, LABEL = sys.argv[1], sys.argv[2]
WEB, PORT = 8782, 9382
Q = type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), functools.partial(Q, directory=WWW))
threading.Thread(target=srv.serve_forever, daemon=True).start()
prof = tempfile.mkdtemp(prefix="abx179-regress-")
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}", "--no-first-run",
                           "--window-size=1200,800", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
VARIANTS = ["", "root=closed", "root=closed&site=same", "root=open", "root=open&site=same", "hide=visibility",
            "hide=above", "root=closed&hide=above", "root=closed&hide=visibility", "hide=below", "hide=scrolled",
            "root=closed&hide=scrolled", "root=closed&hide=below"]
EXTRA = ["badge-shown.html", "badge-hidden.html", "index.html", "frames.html"]


async def main():
    for _ in range(50):
        try:
            ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
            break
        except Exception:
            time.sleep(0.2)
    cdp = await CDP.connect(ws)
    print(LABEL, (await cdp.send("Browser.getVersion"))["product"])
    tid = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
    sent, send = [], cdp.send

    async def counted(method, params=None, **kw):
        sent.append(method)
        return await send(method, params, **kw)
    cdp.send = counted
    tab = Tab(cdp, tid, await cdp.attach(tid))
    pages = [f"vendorframe.html?{v}" for v in VARIANTS] + EXTRA
    for p in pages:
        tab.ctx = None
        await tab.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/{p}"})
        await tab.settle(5)
        await asyncio.sleep(0.3)
        sent.clear()
        t0 = time.monotonic()
        kind = await tab.challenge()
        ms = 1000 * (time.monotonic() - t0)
        print(f"{p:42} challenge={kind!s:40} ax_reads={sent.count('Accessibility.getFullAXTree')} "
              f"describeNode={sent.count('DOM.describeNode')} attach={sent.count('Target.attachToTarget')} {ms:.0f} ms")
    await cdp.close()

try:
    asyncio.run(main())
finally:
    chrome.terminate(); srv.shutdown()
