"""#235 spike 4 (code shared with spike_calls.py): spike 3 found no single held call blocks the screenshot, but spike 2
case G (ten calls at once) blocked everything. Replay the sequences abx sends during a pending navigation: each call
waited on for 2 s (abx: 15 s) as abx does, then a screenshot probe (1 s), the held calls left pending in Chrome.
One fresh tab and pending navigation (/slow/25) per sequence. Spike 2 doc follows. Throwaway headed Chrome on 9557, scratch profile, local servers on
127.0.0.1:8897 (/slow/<s> answers after <s> seconds) and localhost:8898 (a second site, for an out-of-process iframe).
G: during a pending navigation, which calls abx sends on the page's session does Chrome hold (no answer in 3 s)?
H: does Page.captureScreenshot on an out-of-process iframe's own session answer, fail or hang?
I: a page that re-asks confirm() each time it is answered (answered after 0.5 s, as abx's handler does after its
   pause): does a screenshot ever answer between two dialogs?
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

PORT, WEB, WEB2 = 9557, 8897, 8898
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i235-spike2-"))
BASE, OTHER = f"http://127.0.0.1:{WEB}", f"http://localhost:{WEB2}"


class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        if self.path.startswith("/slow/"):
            time.sleep(float(self.path.split("/")[2].split("?")[0]))
        body = f"<!doctype html><title>{self.path}</title><p>took {self.path}</p>"
        if "frame" in self.path:
            body += f"<iframe src='{OTHER}/inner' width=300 height=200></iframe>"
        if "reask" in self.path:
            body += "<button onclick='while (!confirm(\"again?\")) {}'>ask</button>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


class C:
    def __init__(self, url):
        self.ws, self.id, self.res, self.events = connect(url, max_size=None), 0, {}, []
        self.on = {}
        threading.Thread(target=self.reader, daemon=True).start()

    def reader(self):
        with suppress(Exception):
            for raw in self.ws:
                m = json.loads(raw)
                if "id" in m:
                    self.res[m["id"]] = (time.time(), m)
                else:
                    self.events.append((time.time(), m))
                    if fn := self.on.get(m["method"]):
                        threading.Thread(target=fn, args=(m,), daemon=True).start()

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
    return json.dumps(r)[:140]


def main():
    servers = [http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Page)]
    for s in servers:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                               f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}", "--no-first-run",
                               "--no-default-browser-check", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    W = lambda tid: ("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"})
    E = lambda tid: ("Emulation.setFocusEmulationEnabled", {"enabled": True})
    P = lambda tid: ("Page.enable", {})
    A = lambda tid: ("Accessibility.getFullAXTree", {})
    M = lambda tid: ("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": 5, "y": 5, "button": "none", "buttons": 0})
    sequences = {"settle-like: 4 reads": [W, W, W, W],
                 "act started while loading: read, then ready_tab": [W, E, P],
                 "snapshot while loading: read, then AX": [W, A],
                 "ready_tab alone": [E, P],
                 "two fall-through calls posted together, then a read": ["together", E, P, W],
                 "mouse after a held read": [W, M]}
    try:
        for _ in range(100):
            try:
                ver = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1).read())
                break
            except OSError:
                time.sleep(0.2)
        print(f"chrome={ver['Browser']}", flush=True)
        c = C(ver["webSocketDebuggerUrl"])
        for name, seq in sequences.items():
            print(f"=== {name}", flush=True)
            tid = c.send("Target.createTarget", {"url": "about:blank", "newWindow": True, "focus": False})[1]["targetId"]
            sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
            c.send("Emulation.setFocusEmulationEnabled", {"enabled": True}, sid)
            c.send("Page.enable", {}, sid)
            c.send("Page.navigate", {"url": BASE + "/page?seq"}, sid, timeout=20)
            time.sleep(1)
            c.post("Page.navigate", {"url": BASE + "/slow/25?seq", "transitionType": "typed"}, sid)
            time.sleep(1)
            t_nav = time.time()
            together = seq[0] == "together"
            for f in seq[1:] if together else seq:
                method, params = f(tid)
                dt, r = c.send(method, params, sid, timeout=0 if together else 2)
                if not together:
                    sdt, shot = c.send("Page.captureScreenshot", {}, sid, timeout=1)
                    print(f"  {method}: {dt:.3f}s {'TIMEOUT' if r == 'TIMEOUT' else 'answered'}; then screenshot "
                          f"{sdt:.3f}s {'TIMEOUT' if shot == 'TIMEOUT' else 'answered'}", flush=True)
            if together:
                time.sleep(2)
                sdt, shot = c.send("Page.captureScreenshot", {}, sid, timeout=1)
                print(f"  posted {[f(tid)[0] for f in seq[1:]]}; 2 s later screenshot {sdt:.3f}s "
                      f"{'TIMEOUT' if shot == 'TIMEOUT' else 'answered'}", flush=True)
            print(f"  ({time.time() - t_nav:.1f}s into the 25 s navigation)", flush=True)
            c.send("Target.closeTarget", {"targetId": tid})
    finally:
        chrome.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        for s in servers:
            s.shutdown()


if __name__ == "__main__":
    main()
