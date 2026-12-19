"""#285 check 195 diagnosis: replay checks 194-195 with the real abx CLI in a headed Chrome abx launches itself
(throwaway ABX_PROFILE, port 9349), and record Chrome's not-restored reasons for the final `back` through a separate,
test-only CDP session (Page.backForwardCacheNotUsed). Local servers: [::1]:8843 (the Cached handler of t_abx.py) and
127.0.0.1:8844 (a plain page in place of step.html)."""
import asyncio, http.server, json, os, pathlib, socket, subprocess, sys, tempfile, threading, time, urllib.request
from abx.cdp import CDP
ROOT = pathlib.Path(sys.argv[1])
PORT, V6P, V4P = 9349, 8843, 8844
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i285-replay-"))
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {
    "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"), "ABX_AGENT": "cached"}
HITS = []
OK = (b"<title>ok</title><p id=m>loaded</p><script>addEventListener('pageshow', e => { if (e.persisted) "
      b"document.getElementById('m').textContent = 'restored from the back/forward cache' })</script>")
class Cached(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/favicon.ico":
            HITS.append(self.path)
        ok = self.path.startswith("/ok")
        self.send_response(200 if ok else 429)
        if self.path != "/busy":
            self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(b"<title>ok</title><p>ok</p>" if ok else b"<title>Too Many Requests</title><p>slow down</p>")
    def log_message(self, *a): pass
class Plain(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b"<title>step</title>")
    def log_message(self, *a): pass
class S6(http.server.ThreadingHTTPServer): address_family = socket.AF_INET6
srvs = [S6(("::1", V6P), Cached), http.server.ThreadingHTTPServer(("127.0.0.1", V4P), Plain)]
for s in srvs: threading.Thread(target=s.serve_forever, daemon=True).start()
def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True, text=True, timeout=300, cwd=ROOT)
    print(f"$ abx {' '.join(a)} [exit {p.returncode}]", " | ".join(p.stdout.strip().splitlines()[:4]))
    return p
def lift():
    path = RUN / "home" / "pacing.json"; st = json.loads(path.read_text()); st["next"]["::1"] = time.time(); path.write_text(json.dumps(st))
async def listen(tid, notused):
    ver = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))
    cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
    sid = await cdp.attach(tid)
    async def on(p, s=None): notused.append(p)
    cdp.handlers["Page.backForwardCacheNotUsed"] = on
    await cdp.send("Page.enable", session_id=sid)
    return cdp
B = f"http://[::1]:{V6P}"
try:
    abx("open", B + "/busy")
    abx("open", f"http://127.0.0.1:{V4P}/step.html")
    lift()
    abx("back")
    print("   hits so far", HITS)
    abx("open", B + "/ok-ns")
    abx("open", B + "/busy-ns")
    lift()
    tid = json.loads((RUN / "home" / "agents" / "cached.json").read_text())["targetId"]
    notused = []
    async def go():
        cdp = await listen(tid, notused)
        n = len(HITS)
        await asyncio.to_thread(abx, "back")
        await asyncio.sleep(1)
        print("   server hits during back", HITS[n:])
        sid = await cdp.attach(tid)
        r = await cdp.send("Runtime.evaluate", {"expression": "JSON.stringify(performance.getEntriesByType('navigation')[0].notRestoredReasons)", "returnByValue": True}, session_id=sid)
        print("   notRestoredReasons of the document  loaded:", r["result"].get("value"))
        await cdp.close()
    asyncio.run(go())
    for p in notused:
        print("   backForwardCacheNotUsed:", json.dumps([(r.get("type"), r.get("reason")) for r in p.get("notRestoredExplanations", [])]))
    print("   backoff:", json.loads((RUN / "home" / "pacing.json").read_text()).get("backoff"))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"]); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"])
    for s in srvs: s.shutdown()
