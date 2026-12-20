"""#334 spike: where does a history-entry back go while Chrome holds the tab for a pending navigation, and does Chrome
answer it at once? Throwaway headed Chrome on 9343 with a scratch profile; a local server on 127.0.0.1:8792 whose
/never answers after 300 s and whose /once answers at once the first time and after 300 s after that. For each case:
history and target url during the pending navigation, then Page.navigateToHistoryEntry to entries[currentIndex - 1]
(what `abx back` sends), then where the tab is 3 s later. Case K crashes the renderer (Page.crash, test-only) instead.
Test code only: raw CDP over a websocket."""
import http.server
import json
import pathlib
import subprocess
import tempfile
import threading
import time
import urllib.request
from contextlib import suppress

from websockets.sync.client import connect

PORT, WEB = 9343, 8792
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i334-spike-"))
BASE = f"http://127.0.0.1:{WEB}"
HITS = []


class Server(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        HITS.append((round(time.time(), 3), self.path))
        if self.path.startswith("/never") or (self.path.startswith("/once")
                                              and [p for _, p in HITS].count(self.path) > 1):
            time.sleep(300)
        body = (f"<!doctype html><title>{self.path}</title><p>{self.path}</p>"
                f"<a id=a href='{BASE}/never?link'>never</a>").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        if "cookie" in self.path:
            self.send_header("Set-Cookie", f"k={time.time()}")
        self.end_headers()
        with suppress(OSError):
            self.wfile.write(body)

    def log_message(self, *a):
        pass


class C:
    def __init__(self, url):
        self.ws, self.id, self.res = connect(url, max_size=None), 0, {}
        threading.Thread(target=self.reader, daemon=True).start()

    def reader(self):
        with suppress(Exception):
            for raw in self.ws:
                m = json.loads(raw)
                if "id" in m:
                    self.res[m["id"]] = (time.time(), m)

    def post(self, method, params=None, sid=None):
        self.id += 1
        msg = {"id": self.id, "method": method, "params": params or {}}
        if sid:
            msg["sessionId"] = sid
        self.ws.send(json.dumps(msg))
        return self.id, time.time()

    def wait(self, mid, t0, timeout):
        while True:
            if mid in self.res and self.res[mid][0] - t0 <= timeout:
                t, r = self.res[mid]
                return round(t - t0, 3), r.get("result", r.get("error"))
            if time.time() - t0 > timeout:
                return round(time.time() - t0, 3), "TIMEOUT"
            time.sleep(0.01)

    def send(self, method, params=None, sid=None, timeout=4.0):
        return self.wait(*self.post(method, params, sid), timeout)


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Server)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                               f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}", "--no-first-run",
                               "--no-default-browser-check", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                ver = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1).read())
                break
            except OSError:
                time.sleep(0.2)
        print(f"chrome={ver['Browser']}", flush=True)
        c = C(ver["webSocketDebuggerUrl"])

        def tab(*paths):
            tid = c.send("Target.createTarget", {"url": "about:blank", "newWindow": True, "focus": False})[1]["targetId"]
            sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
            c.send("Emulation.setFocusEmulationEnabled", {"enabled": True}, sid)
            c.send("Page.enable", {}, sid)
            for p in paths:
                c.send("Page.navigate", {"url": BASE + p}, sid, timeout=10)
                time.sleep(0.8)
            return tid, sid

        def state(label, tid, sid):
            dt, h = c.send("Page.getNavigationHistory", {}, sid, timeout=2)
            url = c.send("Target.getTargetInfo", {"targetId": tid})[1]["targetInfo"]["url"]
            if isinstance(h, dict):
                cur = h["currentIndex"]
                print(f"  {label}: history ({dt:.3f}s) currentIndex={cur} "
                      f"urls={[e['url'].replace(BASE, '') for e in h['entries']]}; target url={url.replace(BASE, '')}",
                      flush=True)
            else:
                print(f"  {label}: history ({dt:.3f}s) {h}; target url={url}", flush=True)
            return h

        def back(tid, sid, label):
            h = state(f"{label} pending", tid, sid)
            rid, rt0 = c.post("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"}, sid)
            prev = h["entries"][h["currentIndex"] - 1]
            dt, r = c.send("Page.navigateToHistoryEntry", {"entryId": prev["id"]}, sid, timeout=5)
            print(f"  {label}: navigateToHistoryEntry({prev['url'].replace(BASE, '')}) answered in {dt:.3f}s {r}",
                  flush=True)
            fdt, f = c.send("Emulation.setFocusEmulationEnabled", {"enabled": True}, sid, timeout=10)
            print(f"  {label}: focus emulation sent right after: answered in {fdt:.3f}s {f}", flush=True)
            print(f"  {label}: read posted before the back: {c.wait(rid, rt0, 10)}", flush=True)
            time.sleep(3)
            state(f"{label} 3 s after", tid, sid)
            ctx = c.send("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"}, sid, timeout=5)[1]
            if isinstance(ctx, dict) and "executionContextId" in ctx:
                ev = c.send("Runtime.evaluate", {"expression": "[location.href, document.hidden, outerWidth]",
                                                 "contextId": ctx["executionContextId"], "returnByValue": True}, sid)
                print(f"  {label}: page reads [href, hidden, outerWidth] = {ev}", flush=True)
            else:
                print(f"  {label}: read after: {ctx}", flush=True)

        def click_link(tid, sid):
            ctx = c.send("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"}, sid)[1]["executionContextId"]
            c.post("Runtime.evaluate", {"expression": "document.getElementById('a').click()", "contextId": ctx}, sid)

        print("=== L a link click on /p?L1 to /never is pending (history before: /p?L0, /p?L1)", flush=True)
        tid, sid = tab("/p?L0", "/p?L1")
        click_link(tid, sid)
        time.sleep(2)
        back(tid, sid, "L")

        print("=== T a typed Page.navigate from /p?T1 to /never?T is pending (as after `abx open` exits 1)", flush=True)
        tid, sid = tab("/p?T0", "/p?T1")
        c.post("Page.navigate", {"url": BASE + "/never?T", "transitionType": "typed"}, sid)
        time.sleep(2)
        back(tid, sid, "T")

        print("=== H a back from /p?H2&cookie to /once?H1 is pending (its second fetch never answers)", flush=True)
        tid, sid = tab("/p?H0", "/once?H1", "/p?H2&cookie")
        h = c.send("Page.getNavigationHistory", {}, sid)[1]
        c.send("Page.navigateToHistoryEntry", {"entryId": h["entries"][h["currentIndex"] - 1]["id"]}, sid)
        time.sleep(2)
        back(tid, sid, "H")

        print("=== K the renderer of /p?K1 crashed (Page.crash, test-only); history before: /p?K0, /p?K1", flush=True)
        tid, sid = tab("/p?K0", "/p?K1")
        print(f"  Page.crash: {c.send('Page.crash', {}, sid, timeout=2)}", flush=True)
        time.sleep(1)
        back(tid, sid, "K")
    finally:
        chrome.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.shutdown()
        print(f"server hits: {[(round(t - HITS[0][0], 1), p) for t, p in HITS]}", flush=True)


if __name__ == "__main__":
    main()
