"""V285-1 fix, measured on Chrome: the new document's own age, performance.now() (ms on its renderer's monotonic clock,
no wall-clock offset), against the time abx's clock (time.monotonic) saw pass since the step began. A page fetched for
the step began after it, so its age is shorter; a back/forward-cache restore began long before it. Same cases as
r1-coder/repro/entries.py. Throwaway headless Chrome on 9362, local servers on 127.0.0.1:8862 (x.localhost) and
[::1]:8863. Raw CDP. `t0` is taken before the step's doc_before read, as Run.started is before Run.act's."""
import asyncio, http.server, json, pathlib, socket, subprocess, tempfile, threading, time, urllib.request
from abx.cdp import CDP
PORT, V4, V6P = 9362, 8862, 8863
HITS = []


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append(self.headers["Host"] + self.path)
        if self.path.startswith("/redir-x"):
            self.send_response(302); self.send_header("Location", f"http://[::1]:{V6P}/busy-nostore?r"); self.end_headers(); return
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
run = pathlib.Path(tempfile.mkdtemp(prefix="age285-"))
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new", f"--remote-debugging-port={PORT}",
                           f"--user-data-dir={run}", "--no-first-run", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
JS = ("(e => ({origin: performance.timeOrigin, age: performance.now(), status: e.responseStatus, type: e.type, "
      "transferSize: e.transferSize}))(performance.getEntriesByType('navigation')[0])")
B6, X = f"http://[::1]:{V6P}", f"http://x.localhost:{V4}"


async def main():
    time.sleep(3)
    ver = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))
    print("browser:", ver["Browser"])
    cdp = await CDP.connect(ver["webSocketDebuggerUrl"])

    async def run_case(name, steps):
        sid = await cdp.attach((await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"])

        async def entry():
            return (await cdp.send("Runtime.evaluate", {"expression": JS, "returnByValue": True}, session_id=sid))["result"]["value"]
        for kind, arg in steps:
            t0 = time.monotonic()
            before = await entry()
            mark = len(HITS)
            if kind == "nav":
                await cdp.send("Page.navigate", {"url": arg, "transitionType": "typed"}, session_id=sid)
            elif kind == "back":
                h = await cdp.send("Page.getNavigationHistory", session_id=sid)
                await cdp.send("Page.navigateToHistoryEntry", {"entryId": h["entries"][h["currentIndex"] - 1]["id"]}, session_id=sid)
            elif kind == "js":
                await cdp.send("Runtime.evaluate", {"expression": arg}, session_id=sid)
            await asyncio.sleep(1.2)
            now = await entry()
            elapsed = 1000 * (time.monotonic() - t0)
        older = now["origin"] < before["origin"]
        print(f"{name}: status {now['status']} type {now['type']} transferSize {now['transferSize']}; hits {HITS[mark:]}; "
              f"looks older than doc_before {older}; age {now['age']:.0f} ms vs step {elapsed:.0f} ms -> "
              f"{'began before the step: restored' if now['age'] > elapsed else 'began during the step: fetched'}; "
              f"new rule restored={older and now['age'] > elapsed}")
    await run_case("A cached 429, back", [("nav", B6 + "/list-a"), ("nav", B6 + "/busy"), ("nav", B6 + "/list-b"), ("back", None)])
    await run_case("B no-store 429, back", [("nav", B6 + "/list-a"), ("nav", B6 + "/busy-nostore"), ("nav", B6 + "/list-b"), ("back", None)])
    await run_case("C bfcache 200, back", [("nav", B6 + "/list-a"), ("nav", B6 + "/busy-nostore"), ("back", None)])
    await run_case("D bfcache 200, page script history.back()", [("nav", B6 + "/list-a"), ("nav", B6 + "/jsback"), ("js", "history.back()")])
    await run_case("E cross-origin redirect to 429", [("nav", X + "/list-a"), ("nav", X + "/redir-x")])
    await run_case("H no-store 200, back", [("nav", B6 + "/list-nostore"), ("nav", B6 + "/busy-nostore"), ("back", None)])
    await run_case("I forward link nav to cached 200", [("nav", B6 + "/list-c"), ("nav", B6 + "/list-d"), ("js", f"location.href='{B6}/list-c'")])
    await run_case("J bfcache forward, page script history.forward()", [("nav", B6 + "/list-e"), ("nav", B6 + "/list-f"), ("back", None), ("js", "history.forward()")])
    await cdp.close()
try:
    asyncio.run(main())
finally:
    chrome.terminate(); chrome.wait(5); s4.shutdown(); s6.shutdown()
