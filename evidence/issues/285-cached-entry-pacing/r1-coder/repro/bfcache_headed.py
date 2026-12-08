"""#285 check 195 diagnosis: in a headed Chrome launched the way abx launches it (open -na, throwaway profile, port
9349), does `back` from a 429 page restore the 200 page before it from the back/forward cache? A no-store 200 and a
cacheable 200, with Chrome's not-restored reasons (Page.backForwardCacheNotUsed) and a pageshow(persisted) marker.
Raw CDP, test only; local server on [::1]:8843."""
import asyncio, http.server, json, pathlib, socket, subprocess, tempfile, threading, time, urllib.request
from abx.cdp import CDP
PORT, V6P = 9349, 8843
HITS = []
PAGE = (b"<title>ok</title><p id=m>fresh</p><script>addEventListener('pageshow', e => { if (e.persisted) "
        b"document.getElementById('m').textContent = 'restored from bfcache' })</script>")
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append(self.path)
        ok = self.path.startswith("/ok")
        self.send_response(200 if ok else 429); self.send_header("Content-Type", "text/html")
        if self.path.endswith("-ns"): self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(PAGE if ok else b"<title>busy</title>")
    def log_message(self, *a): pass
class S6(http.server.ThreadingHTTPServer): address_family = socket.AF_INET6
s6 = S6(("::1", V6P), H); threading.Thread(target=s6.serve_forever, daemon=True).start()
prof = pathlib.Path(tempfile.mkdtemp(prefix="i285-headed-"))
subprocess.run(["open", "-na", "Google Chrome", "--args", f"--user-data-dir={prof}", f"--remote-debugging-port={PORT}",
                "--remote-debugging-address=127.0.0.1", "--no-first-run", "--no-default-browser-check"], check=True)
B6 = f"http://[::1]:{V6P}"
JS = ("(e => JSON.stringify({marker: document.getElementById('m') && document.getElementById('m').textContent, "
      "origin: performance.timeOrigin, type: e.type, transferSize: e.transferSize}))(performance.getEntriesByType('navigation')[0])")
async def main():
    for _ in range(60):
        try:
            ver = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version")); break
        except OSError:
            time.sleep(0.25)
    print("browser:", ver["Browser"], "| headed, launched like chrome.launch")
    cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
    for ok in ("/ok", "/ok-ns"):
        tid = (await cdp.send("Target.createTarget", {"url": "about:blank", "newWindow": True}))["targetId"]
        sid = await cdp.attach(tid)
        notused = []
        async def on_notused(p, s=None):
            notused.append(p)
        cdp.handlers["Page.backForwardCacheNotUsed"] = on_notused
        await cdp.send("Page.enable", session_id=sid)
        async def nav(u):
            await cdp.send("Page.navigate", {"url": u, "transitionType": "typed"}, session_id=sid); await asyncio.sleep(1.5)
        async def entry():
            return (await cdp.send("Runtime.evaluate", {"expression": JS, "returnByValue": True}, session_id=sid))["result"]["value"]
        await nav(B6 + ok)
        first = await entry()
        await nav(B6 + "/busy-ns")
        mark = len(HITS)
        h = await cdp.send("Page.getNavigationHistory", session_id=sid)
        await cdp.send("Page.navigateToHistoryEntry", {"entryId": h["entries"][h["currentIndex"] - 1]["id"]}, session_id=sid)
        await asyncio.sleep(2)
        print(f"{ok}: first {first}")
        print(f"{ok}: after back {await entry()} server hits during back {HITS[mark:]}")
        for p in notused:
            print(f"{ok}: backForwardCacheNotUsed reasons:", json.dumps([r.get("reason") for r in p.get("notRestoredExplanations", [])]))
    await cdp.close()
try:
    asyncio.run(main())
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={prof}"]); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={prof}"]); s6.shutdown()
