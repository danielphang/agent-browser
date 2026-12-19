"""#285: does a service-worker-handled navigation that the SW fetches from the network report transferSize > 0?
(A real site's 429 must still hold it.) Throwaway headless Chrome on 9347, local server on [::1]:8841. Raw CDP."""
import asyncio, http.server, json, pathlib, socket, subprocess, tempfile, threading, time, urllib.request
from abx.cdp import CDP
PORT, V6P = 9347, 8841
HITS = []
SW = b"self.addEventListener('install', e => self.skipWaiting()); self.addEventListener('activate', e => e.waitUntil(clients.claim()));\n" \
     b"self.addEventListener('fetch', e => { if (e.request.mode === 'navigate') e.respondWith(fetch(e.request)); });"
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append(self.path)
        if self.path == "/sw.js":
            self.send_response(200); self.send_header("Content-Type", "text/javascript"); self.end_headers(); self.wfile.write(SW); return
        busy = self.path.startswith("/busy")
        self.send_response(429 if busy else 200); self.send_header("Content-Type", "text/html"); self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b"<title>t</title><script>navigator.serviceWorker.register('/sw.js')</script><p>x</p>")
    def log_message(self, *a): pass
class S6(http.server.ThreadingHTTPServer): address_family = socket.AF_INET6
s6 = S6(("::1", V6P), H); threading.Thread(target=s6.serve_forever, daemon=True).start()
run = pathlib.Path(tempfile.mkdtemp(prefix="i285sw-"))
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", f"--remote-debugging-port={PORT}",
                           f"--user-data-dir={run}", "--no-first-run", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
JS = ("(e => JSON.stringify({status: e.responseStatus, type: e.type, transferSize: e.transferSize, deliveryType: e.deliveryType, "
      "workerStart: e.workerStart, controlled: !!navigator.serviceWorker.controller}))(performance.getEntriesByType('navigation')[0])")
B6 = f"http://[::1]:{V6P}"
async def main():
    time.sleep(3)
    cdp = await CDP.connect(json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"])
    sid = await cdp.attach((await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"])
    async def nav(u):
        await cdp.send("Page.navigate", {"url": u, "transitionType": "typed"}, session_id=sid); await asyncio.sleep(1.5)
        return (await cdp.send("Runtime.evaluate", {"expression": JS, "returnByValue": True}, session_id=sid))["result"]["value"]
    print("first load (installs SW):", await nav(B6 + "/home"))
    print("second 200 (SW-controlled):", await nav(B6 + "/page"))
    mark = len(HITS)
    print("429 via SW passthrough:", await nav(B6 + "/busy"), "server hits:", HITS[mark:])
    await cdp.close()
try:
    asyncio.run(main())
finally:
    chrome.terminate(); chrome.wait(5); s6.shutdown()
