"""V285-1 premise 1, measured: does performance.timeOrigin carry a wall-clock offset fixed once per renderer process?
If so, two processes started at different times disagree by however far the wall clock moved against the monotonic
clock between their starts (NTP slew, or a machine sleep), and ordering timeOrigins across them is unsound.
Throwaway headless Chrome on 9361 (temp profile), local server on 127.0.0.1:8861 reached as <name>.localhost (one site,
so one renderer process, per name). Tabs A and B open at t=0; tab Cn opens on a new site every STEP seconds.
skew(X, Y) = Y's (timeOrigin + now()) minus X's at the same instant (X read before and after Y, interpolated), median
of 40. Prediction if the offset is fixed per process: skew(A, B) stays ~0, skew(A, Cn) equals the wall-vs-monotonic
drift Python measured between t=0 and Cn's start, and each skew stays put afterwards."""
import asyncio, http.server, json, pathlib, statistics, subprocess, sys, tempfile, threading, time, urllib.request
from abx.cdp import CDP

PORT, WEB, STEP, ROUNDS = 9361, 8861, int(sys.argv[1]) if len(sys.argv) > 1 else 240, 4
NOW = "performance.timeOrigin + performance.now()"


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Embedder-Policy", "require-corp")
        self.end_headers()
        self.wfile.write(b"<title>t</title><p>x</p>")

    def log_message(self, *a):
        pass


def wall_minus_mono():
    best = min(((b - a), w - (a + b) / 2) for a, w, b in
               ((time.monotonic(), time.time(), time.monotonic()) for _ in range(2000)))
    return best[1]


srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
prof = pathlib.Path(tempfile.mkdtemp(prefix="skew285-"))
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}", "--no-first-run",
                           "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


async def main():
    time.sleep(3)
    ver = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))
    print("browser:", ver["Browser"], flush=True)
    cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
    tabs, born = {}, {}
    w0 = wall_minus_mono()

    async def ev(sid, expr):
        return (await cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}, session_id=sid))["result"]["value"]

    async def open_tab(name):
        tid = (await cdp.send("Target.createTarget", {"url": f"http://{name}.localhost:{WEB}/"}))["targetId"]
        sid = await cdp.attach(tid)
        await asyncio.sleep(1.5)
        tabs[name], born[name] = sid, (wall_minus_mono() - w0) * 1e6
        print(f"open {name}: crossOriginIsolated={await ev(sid, 'crossOriginIsolated')} "
              f"python drift at open {born[name]:.0f} us", flush=True)

    async def skew(x, y):
        out = []
        for _ in range(40):
            a = await ev(tabs[x], NOW)
            b = await ev(tabs[y], NOW)
            c = await ev(tabs[x], NOW)
            out.append((c - a, b - (a + c) / 2))
        out.sort()
        return statistics.median(s for _, s in out[:20]) * 1000  # the 20 tightest brackets, ms -> us

    async def report(t):
        drift = (wall_minus_mono() - w0) * 1e6
        parts = [f"t={t:5.0f}s python wall-minus-monotonic drift since t0 {drift:8.0f} us"]
        for name in tabs:
            if name != "a":
                parts.append(f"skew(a,{name})={await skew('a', name):8.0f} us (drift at its open {born[name]:6.0f})")
        lag = statistics.median([await ev(tabs["a"], f"Date.now() - ({NOW})") for _ in range(20)]) * 1000
        parts.append(f"a: Date.now() - ({NOW}) = {lag:6.0f} us")
        print("; ".join(parts), flush=True)

    start = time.monotonic()
    await open_tab("a")
    await open_tab("b")
    await report(time.monotonic() - start)
    for n in range(1, ROUNDS + 1):
        await asyncio.sleep(STEP)
        await open_tab(f"c{n}")
        await report(time.monotonic() - start)
    await cdp.close()


try:
    asyncio.run(main())
finally:
    chrome.terminate()
    chrome.wait(5)
    srv.shutdown()
