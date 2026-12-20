"""#285: transferSize of Chrome's own error page for an empty-body 429 (ERR_HTTP_RESPONSE_CODE_FAILURE, #13 V2),
fresh and after back (cacheable and no-store). Throwaway headless Chrome on 9347, local server on [::1]:8841. Raw CDP."""
import asyncio, http.server, json, pathlib, socket, subprocess, tempfile, threading, time, urllib.request
from abx.cdp import CDP
PORT, V6P = 9347, 8841
HITS = []
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append(self.path)
        if self.path.startswith("/empty"):
            self.send_response(429); self.send_header("Content-Length", "0")
            if "nostore" in self.path: self.send_header("Cache-Control", "no-store")
            self.end_headers(); return
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b"<title>t</title>")
    def log_message(self, *a): pass
class S6(http.server.ThreadingHTTPServer): address_family = socket.AF_INET6
s6 = S6(("::1", V6P), H); threading.Thread(target=s6.serve_forever, daemon=True).start()
run = pathlib.Path(tempfile.mkdtemp(prefix="i285e-"))
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", f"--remote-debugging-port={PORT}",
                           f"--user-data-dir={run}", "--no-first-run", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
JS = ("(e => JSON.stringify({href: location.href, origin: performance.timeOrigin, status: e.responseStatus, type: e.type, "
      "transferSize: e.transferSize, deliveryType: e.deliveryType}))(performance.getEntriesByType('navigation')[0] || {})")
B6 = f"http://[::1]:{V6P}"
async def main():
    time.sleep(3)
    cdp = await CDP.connect(json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"])
    for empty in ("/empty", "/empty-nostore"):
        sid = await cdp.attach((await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"])
        async def entry():
            return (await cdp.send("Runtime.evaluate", {"expression": JS, "returnByValue": True}, session_id=sid))["result"]["value"]
        async def nav(u):
            r = await cdp.send("Page.navigate", {"url": u, "transitionType": "typed"}, session_id=sid); await asyncio.sleep(1.2)
            return r.get("errorText")
        HITS.clear()
        await nav(B6 + "/list-a")
        err = await nav(B6 + empty)
        print(f"{empty} fresh: errorText={err} {await entry()}")
        await nav(B6 + "/list-b")
        mark = len(HITS)
        h = await cdp.send("Page.getNavigationHistory", session_id=sid)
        await cdp.send("Page.navigateToHistoryEntry", {"entryId": h["entries"][h["currentIndex"] - 1]["id"]}, session_id=sid)
        await asyncio.sleep(1.5)
        print(f"{empty} after back: {await entry()} server hits during back: {HITS[mark:]}")
    await cdp.close()
try:
    asyncio.run(main())
finally:
    chrome.terminate(); chrome.wait(5); s6.shutdown()
