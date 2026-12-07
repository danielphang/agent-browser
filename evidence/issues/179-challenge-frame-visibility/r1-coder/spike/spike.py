"""#179 spike: what each signal sees of a captcha-like iframe on local stand-ins (headless throwaway Chrome, no network).
Run: uv run --project abx python <this file>   (from the worktree root)"""
import asyncio, functools, http.server, json, os, subprocess, tempfile, threading, time, urllib.request
from abx.cdp import CDP, CDPError
from abx.page import Tab, FRAMES_JS, VENDORS

HERE = os.path.dirname(os.path.abspath(__file__))
WEB, PORT = 8781, 9381
srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), functools.partial(
    type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=os.path.join(HERE, "www")))
threading.Thread(target=srv.serve_forever, daemon=True).start()
prof = tempfile.mkdtemp(prefix="abx179-spike-")
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}", "--no-first-run",
                           "--window-size=800,600", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
OWNER_JS = """function () {
  const r = this.getBoundingClientRect(), s = getComputedStyle(this);
  return {src: this.src, rect: [r.x, r.y, r.width, r.height], visibility: s.visibility,
          checkVisibility: this.checkVisibility({visibilityProperty: true, opacityProperty: true}),
          scroll: [scrollX, scrollY, document.documentElement.scrollWidth, document.documentElement.scrollHeight]};
}"""
PAGES = ["visible.html", "below.html", "offscreen.html", "badge-shown.html", "badge-hidden.html", "shadow-open.html",
         "shadow-inproc.html", "shadow-oopif.html"]


async def main():
    for _ in range(50):
        try:
            ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
            break
        except Exception:
            time.sleep(0.2)
    cdp = await CDP.connect(ws)
    print("browser", (await cdp.send("Browser.getVersion"))["product"])
    tid = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
    tab = Tab(cdp, tid, await cdp.attach(tid))
    for p in PAGES:
        tab.ctx = None
        await tab.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/{p}"})
        await tab.settle(5)
        await asyncio.sleep(0.5)
        print(f"\n== {p}")
        print("  FRAMES_JS:", json.dumps(await tab.eval(FRAMES_JS)))
        print("  window.length:", await tab.eval("window.length"), " querySelectorAll iframe:",
              await tab.eval("document.querySelectorAll('iframe').length"))
        infos = (await cdp.send("Target.getTargets"))["targetInfos"]
        print("  iframe targets:", [(t["url"], t.get("parentFrameId") == tid) for t in infos if t["type"] == "iframe"])
        t0 = time.monotonic()
        nodes = (await tab.send("Accessibility.getFullAXTree"))["nodes"]
        print(f"  AX read {1000 * (time.monotonic() - t0):.0f} ms, {len(nodes)} nodes")
        for n in nodes:
            if n.get("role", {}).get("value") == "Iframe":
                b = n.get("backendDOMNodeId")
                print("  AX Iframe ignored=%s backend=%s reasons=%s" % (n.get("ignored"), b,
                      [r["name"] for r in n.get("ignoredReasons", [])]))
                if b:
                    try:
                        print("    owner:", json.dumps(await tab.call(b, OWNER_JS)))
                        print("    quads:", (await tab.send("DOM.getContentQuads", {"backendNodeId": b}))["quads"])
                    except CDPError as e:
                        print("    error:", e)
                    d = (await tab.send("DOM.describeNode", {"backendNodeId": b}))["node"]
                    print("    describeNode:", d.get("frameId", "")[:8], dict(zip(d.get("attributes", [])[::2],
                                                                                d.get("attributes", [])[1::2])).get("src"))
    await cdp.close()

try:
    asyncio.run(main())
finally:
    chrome.terminate(); srv.shutdown()
