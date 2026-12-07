"""#179 r1-verifier: Tab.challenge() (an act's look) of whichever abx this runs under, on local stand-ins, in a headless
throwaway Chrome (no network beyond 127.0.0.1/localhost). Per page, 3 looks: the verdict, AX reads and
DOM.describeNode calls per look, and the longest gap the page's own 10 ms heartbeat saw during the looks (pages that
define window.__gap). Usage, from the worktree root:
    uv run --project <abx tree>/abx python <this file> <www dir> <label> <page>...
"""
import asyncio, functools, http.server, json, shutil, subprocess, sys, tempfile, threading, time, urllib.request
from abx.cdp import CDP
from abx.page import Tab

WWW, LABEL, PAGES = sys.argv[1], sys.argv[2], sys.argv[3:]
WEB, PORT = 8786, 9386
Q = type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), functools.partial(Q, directory=WWW))
threading.Thread(target=srv.serve_forever, daemon=True).start()
prof = tempfile.mkdtemp(prefix="abx179-verify-")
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
    print(LABEL, (await cdp.send("Browser.getVersion"))["product"])
    tid = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
    sent, send = [], cdp.send

    async def counted(method, params=None, **kw):
        sent.append(method)
        return await send(method, params, **kw)
    cdp.send = counted
    tab = Tab(cdp, tid, await cdp.attach(tid))
    for p in PAGES:
        tab.ctx = None
        await tab.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/{p}"})
        await tab.settle(8)
        await asyncio.sleep(0.5)
        main_world = lambda e: send("Runtime.evaluate", {"expression": e, "returnByValue": True}, session_id=tab.sid)
        await main_world("window.__gap = 0")
        sent.clear()
        kinds, ms = [], []
        for _ in range(3):
            t0 = time.monotonic()
            kinds.append(await tab.challenge())
            ms.append(round(1000 * (time.monotonic() - t0)))
        await asyncio.sleep(0.1)
        gap = (await main_world("window.__gap"))["result"].get("value")
        print(f"{p:52} challenge={kinds[0]!s:38} same_x3={len(set(kinds)) == 1} "
              f"ax_reads={sent.count('Accessibility.getFullAXTree')}/3 describeNode={sent.count('DOM.describeNode')}/3 "
              f"attach={sent.count('Target.attachToTarget')} look_ms={ms} page_max_gap_ms={gap if gap is None else round(gap)}")
    await cdp.close()

try:
    asyncio.run(main())
finally:
    chrome.terminate(); srv.shutdown(); shutil.rmtree(prof, ignore_errors=True)
