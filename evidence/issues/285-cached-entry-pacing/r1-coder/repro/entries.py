"""#285: what the navigation timing entry and timeOrigin say in each case check_status must decide.
Throwaway headless Chrome on 9347, local servers on 127.0.0.1:8840 (x.localhost) and [::1]:8841. Raw CDP."""
import asyncio, http.server, json, pathlib, socket, subprocess, tempfile, threading, time, urllib.request
from abx.cdp import CDP
PORT, V4, V6P = 9347, 8840, 8841
HITS = []
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append(self.headers["Host"] + self.path)
        if self.path.startswith("/redir-x"):
            self.send_response(302); self.send_header("Location", f"http://[::1]:{V6P}/busy-nostore?r"); self.end_headers(); return
        if self.path.startswith("/redir-same"):
            self.send_response(302); self.send_header("Location", "/busy-nostore?s"); self.end_headers(); return
        busy = self.path.startswith("/busy")
        self.send_response(429 if busy else 200); self.send_header("Content-Type", "text/html")
        if "nostore" in self.path: self.send_header("Cache-Control", "no-store")
        self.end_headers()
        body = "<title>t</title><p>x</p>"
        if self.path.startswith("/jsback"):
            body += "<button onclick='history.back()'>Back</button>"
        self.wfile.write(body.encode())
    def log_message(self, *a): pass
class S6(http.server.ThreadingHTTPServer): address_family = socket.AF_INET6
s4 = http.server.ThreadingHTTPServer(("127.0.0.1", V4), H); s6 = S6(("::1", V6P), H)
for s in (s4, s6): threading.Thread(target=s.serve_forever, daemon=True).start()
run = pathlib.Path(tempfile.mkdtemp(prefix="i285-"))
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", f"--remote-debugging-port={PORT}",
                           f"--user-data-dir={run}", "--no-first-run", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
JS = ("(e => JSON.stringify({origin: performance.timeOrigin, status: e.responseStatus, type: e.type, transferSize: e.transferSize, "
      "deliveryType: e.deliveryType, bfcr: performance.getEntriesByType('back-forward-cache-restoration').length}))"
      "(performance.getEntriesByType('navigation')[0])")
B6 = f"http://[::1]:{V6P}"
X = f"http://x.localhost:{V4}"
async def main():
    time.sleep(3)
    ver = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))
    print("browser:", ver["Browser"])
    cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
    async def fresh_tab():
        tid = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
        return await cdp.attach(tid)
    async def run_case(name, steps):
        sid = await fresh_tab()
        HITS.clear()
        async def entry():
            return json.loads((await cdp.send("Runtime.evaluate", {"expression": JS, "returnByValue": True}, session_id=sid))["result"]["value"])
        before = None
        for kind, arg in steps:
            before = await entry() if kind != "nav" or before is None else before
            mark = len(HITS)
            if kind == "nav":
                await cdp.send("Page.navigate", {"url": arg, "transitionType": "typed"}, session_id=sid)
            elif kind == "back":
                h = await cdp.send("Page.getNavigationHistory", session_id=sid)
                await cdp.send("Page.navigateToHistoryEntry", {"entryId": h["entries"][h["currentIndex"] - 1]["id"]}, session_id=sid)
            elif kind == "js":
                await cdp.send("Runtime.evaluate", {"expression": arg}, session_id=sid)
            await asyncio.sleep(1.2)
            before_last = before
            before = await entry()
        last = steps[-1]
        print(f"{name}: last step {last[0]} -> {json.dumps(before)}; doc_before={before_last['origin'] if before_last else None} "
              f"doc<doc_before={before['origin'] < before_last['origin'] if before_last else None}; hits during last step: {HITS[mark:]}")
    await run_case("A cached 429, back", [("nav", B6 + "/list-a"), ("nav", B6 + "/busy"), ("nav", B6 + "/list-b"), ("back", None)])
    await run_case("B no-store 429, back", [("nav", B6 + "/list-a"), ("nav", B6 + "/busy-nostore"), ("nav", B6 + "/list-b"), ("back", None)])
    await run_case("C bfcache 200, back", [("nav", B6 + "/list-a"), ("nav", B6 + "/busy-nostore"), ("back", None)])
    await run_case("D bfcache 200, page script history.back()", [("nav", B6 + "/list-a"), ("nav", B6 + "/jsback"), ("js", "history.back()")])
    await run_case("E cross-origin redirect to 429", [("nav", X + "/list-a"), ("nav", X + "/redir-x")])
    await run_case("F same-origin redirect to 429", [("nav", B6 + "/list-a"), ("nav", B6 + "/redir-same")])
    await run_case("G typed open of an already cached 429 URL", [("nav", B6 + "/busy2"), ("nav", B6 + "/list-a"), ("nav", B6 + "/busy2")])
    await run_case("H no-store 200 (not bfcached), back", [("nav", B6 + "/list-nostore"), ("nav", B6 + "/busy-nostore"), ("back", None)])
    await run_case("I forward link nav to cached 200", [("nav", B6 + "/list-c"), ("nav", B6 + "/list-d"), ("js", f"location.href='{B6}/list-c'")])
    await cdp.close()
try:
    asyncio.run(main())
finally:
    chrome.terminate(); chrome.wait(5); s4.shutdown(); s6.shutdown()
