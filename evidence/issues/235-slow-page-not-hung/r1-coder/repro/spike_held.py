"""#235 spike: while Chrome holds page reads for a pending cross-document navigation, does Page.captureScreenshot still
answer (it does not for a JS dialog or a busy page, #289 spike_shot.txt)? Throwaway headed Chrome on 9557, scratch
profile, a local server on 127.0.0.1:8897 whose /slow/<s> answers after <s> seconds. For each case: send a read
(Page.createIsolatedWorld, as abx's first message of every read), then Page.captureScreenshot (2 s timeout), and log
when each answers. Test code only: raw CDP over a websocket."""
import http.server
import json
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from contextlib import suppress

from websockets.sync.client import connect

PORT, WEB = 9557, 8897
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i235-spike-"))
BASE = f"http://127.0.0.1:{WEB}"
HITS = []


class Slow(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append((round(time.time(), 3), self.path))
        if self.path == "/favicon.ico":
            return self.send_error(404)
        if self.path.startswith("/slow/"):
            time.sleep(float(self.path.split("/")[2].split("?")[0]))
        if self.path.startswith("/twice") and [p for _, p in HITS].count(self.path) > 1:
            time.sleep(12)
        body = (f"<!doctype html><title>{self.path}</title><p>took {self.path}</p>"
                f"<a id=a href='{BASE}/slow/12?link'>slow link</a>").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        if "cookie" in self.path:
            self.send_header("Set-Cookie", f"k={time.time()}")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class C:
    def __init__(self, url):
        self.ws, self.id, self.res, self.events = connect(url, max_size=None), 0, {}, []
        threading.Thread(target=self.reader, daemon=True).start()

    def reader(self):
        with suppress(Exception):
            for raw in self.ws:
                m = json.loads(raw)
                if "id" in m:
                    self.res[m["id"]] = (time.time(), m)
                else:
                    self.events.append((time.time(), m))

    def post(self, method, params=None, sid=None):
        self.id += 1
        msg = {"id": self.id, "method": method, "params": params or {}}
        if sid:
            msg["sessionId"] = sid
        self.ws.send(json.dumps(msg))
        return self.id, time.time()

    def wait(self, mid, t0, timeout):
        """The answer to call `mid` sent at `t0`, if it came within `timeout` of `t0` (one that came in time is
        returned even when this is asked later: spike_calls-r0-wait-bug.txt asked too late and printed TIMEOUT)."""
        while True:
            if mid in self.res and self.res[mid][0] - t0 <= timeout:
                t, r = self.res[mid]
                return round(t - t0, 3), r.get("result", r.get("error"))
            if time.time() - t0 > timeout:
                return round(time.time() - t0, 3), "TIMEOUT"
            time.sleep(0.01)

    def send(self, method, params=None, sid=None, timeout=4.0):
        return self.wait(*self.post(method, params, sid), timeout)


def short(r):
    if isinstance(r, dict) and "data" in r:
        return f"<png {len(r['data'])} b64 chars>"
    return json.dumps(r)[:160]


def probe(c, sid, label, frame):
    """A read and a screenshot, both sent now; the read is waited on for up to 30 s afterwards."""
    rid, rt0 = c.post("Page.createIsolatedWorld", {"frameId": frame, "worldName": "abx"}, sid)
    sdt, shot = c.send("Page.captureScreenshot", {}, sid, timeout=2)
    hdt, hist = c.send("Page.getNavigationHistory", {}, sid, timeout=2)
    print(f"  {label}: screenshot {sdt:.3f}s {short(shot)}", flush=True)
    if isinstance(hist, dict):
        print(f"  {label}: history currentIndex={hist['currentIndex']} "
              f"urls={[e['url'] for e in hist['entries']]}", flush=True)
    rdt, read = c.wait(rid, rt0, 30)
    print(f"  {label}: read (createIsolatedWorld) answered after {rdt:.3f}s {short(read)}", flush=True)


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Slow)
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

        def new_tab(path):
            tid = c.send("Target.createTarget", {"url": "about:blank", "newWindow": True, "focus": False})[1]["targetId"]
            sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
            c.send("Emulation.setFocusEmulationEnabled", {"enabled": True}, sid)
            c.send("Page.enable", {}, sid)
            print(f"  navigate {path}: {c.send('Page.navigate', {'url': BASE + path}, sid, timeout=20)}", flush=True)
            time.sleep(1)
            return tid, sid

        def js(sid, frame, expr):
            ctx = c.send("Page.createIsolatedWorld", {"frameId": frame, "worldName": "abx"}, sid)[1]["executionContextId"]
            return c.post("Runtime.evaluate", {"expression": expr, "contextId": ctx}, sid)

        print("=== A live page (control)", flush=True)
        tid, sid = new_tab("/page?A")
        probe(c, sid, "live", tid)

        print("=== B browser-initiated Page.navigate to /slow/12 (answer not awaited), probed 2 s later", flush=True)
        tid, sid = new_tab("/page?B")
        nid, nt0 = c.post("Page.navigate", {"url": BASE + "/slow/12?B", "transitionType": "typed"}, sid)
        time.sleep(2)
        probe(c, sid, "pending typed", tid)
        print(f"  Page.navigate answered after {c.wait(nid, nt0, 30)}", flush=True)

        print("=== C renderer-initiated (a link's location change) to /slow/12, probed 2 s later", flush=True)
        tid, sid = new_tab("/page?C")
        js(sid, tid, "document.getElementById('a').click()")
        time.sleep(2)
        probe(c, sid, "pending link", tid)

        print("=== D back to a no-store page whose second fetch answers after 12 s (the next page sets a cookie)",
              flush=True)
        tid, sid = new_tab("/twice?D")
        c.send("Page.navigate", {"url": BASE + "/page?D2&cookie"}, sid, timeout=10)
        time.sleep(1)
        h = c.send("Page.getNavigationHistory", {}, sid)[1]
        prev = h["entries"][h["currentIndex"] - 1]
        print(f"  back to {prev['url']}: {c.send('Page.navigateToHistoryEntry', {'entryId': prev['id']}, sid)}",
              flush=True)
        time.sleep(2)
        probe(c, sid, "pending back", tid)

        print("=== E a JS alert open (control: #289 says the screenshot times out)", flush=True)
        tid, sid = new_tab("/page?E")
        js(sid, tid, "setTimeout(() => alert('spike'), 200)")
        time.sleep(1)
        rid, rt0 = c.post("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"}, sid)
        print(f"  dialog: screenshot {c.send('Page.captureScreenshot', {}, sid, timeout=2)[0]:.3f}s", flush=True)
        print(f"  dialog: read after 4 s: {c.wait(rid, rt0, 4)[1]}", flush=True)
        c.send("Page.handleJavaScriptDialog", {"accept": True}, sid)
        print(f"  dialog answered; read: {c.wait(rid, rt0, 4)}", flush=True)

        print("=== F an alert the old page opens while a navigation to /slow/12 is pending", flush=True)
        tid, sid = new_tab("/page?F")
        js(sid, tid, "setTimeout(() => alert('during'), 1500); document.getElementById('a').click()")
        time.sleep(3)
        dialogs = [m['params'] for t, m in c.events if m.get('method') == 'Page.javascriptDialogOpening'
                   and m.get('sessionId') == sid]
        print(f"  dialog events on this session: {dialogs}", flush=True)
        probe(c, sid, "pending + alert", tid)
    finally:
        chrome.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.shutdown()
        print(f"server hits: {HITS}", flush=True)


if __name__ == "__main__":
    main()
