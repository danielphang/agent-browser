"""#289 spike 3: is a fast Page.captureScreenshot error specific to a crashed renderer? Full Target.getTargets info for a
crashed, a dialog-blocked and a live tab, then Page.captureScreenshot (2 s timeout) on each, with the window normal and
minimized (Browser.setWindowBounds, test code only), and on a hung page (a busy loop). Throwaway headed Chrome on
9556, scratch profile, local server on 127.0.0.1:8899."""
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

PORT, WEB = 9556, 8899
ROOT = pathlib.Path(__file__).resolve().parents[5]
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i289-spike3-"))
BASE = f"http://127.0.0.1:{WEB}"


class C:
    def __init__(self, url):
        self.ws, self.id, self.res = connect(url, max_size=None), 0, {}
        threading.Thread(target=self.reader, daemon=True).start()

    def reader(self):
        with suppress(Exception):
            for raw in self.ws:
                m = json.loads(raw)
                if "id" in m:
                    self.res[m["id"]] = m

    def send(self, method, params=None, sid=None, timeout=4.0):
        self.id += 1
        mid, t0 = self.id, time.time()
        msg = {"id": mid, "method": method, "params": params or {}}
        if sid:
            msg["sessionId"] = sid
        self.ws.send(json.dumps(msg))
        while time.time() - t0 < timeout:
            if mid in self.res:
                r = self.res[mid]
                return round(time.time() - t0, 3), r.get("result", r.get("error"))
            time.sleep(0.01)
        return round(time.time() - t0, 3), "TIMEOUT"


def shot(c, sid):
    dt, r = c.send("Page.captureScreenshot", {}, sid, timeout=2)
    return f"{dt:.3f}s " + (f"<png {len(r['data'])} b64 chars>" if isinstance(r, dict) and "data" in r else json.dumps(r))


def main():
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                            str(RUN / "probe.jsonl"), str(WEB)])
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
        print(f"chrome={ver['Browser']}")
        c = C(ver["webSocketDebuggerUrl"])
        tabs = {}
        for kind, path in (("live", "/page2.html?tag=live"), ("crashed", "/page2.html?tag=crashed"),
                           ("dialog", "/jsdialog.html?tag=dlg"), ("hung", "/page2.html?tag=hung")):
            tid = c.send("Target.createTarget", {"url": "about:blank", "newWindow": True, "focus": False})[1]["targetId"]
            sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
            c.send("Page.navigate", {"url": BASE + path}, sid)
            time.sleep(1.5)
            if kind == "crashed":
                c.send("Page.crash", {}, sid, timeout=1)
            elif kind == "dialog":
                c.send("Runtime.evaluate", {"expression": "setTimeout(() => alert('left open'), 100); 1"}, sid)
            elif kind == "hung":
                c.send("Runtime.evaluate", {"expression": "setTimeout(() => { for (;;) {} }, 100); 1"}, sid)
            time.sleep(1.0)
            tabs[kind] = tid
        for state in ("normal", "minimized"):
            print(f"=== windows {state}")
            for kind, tid in tabs.items():
                sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
                if state == "minimized":
                    win = c.send("Browser.getWindowForTarget", {"targetId": tid})[1]
                    c.send("Browser.setWindowBounds", {"windowId": win["windowId"], "bounds": {"windowState": "minimized"}})
                    time.sleep(1.0)
                    print(f"  {kind}: window {json.dumps(c.send('Browser.getWindowBounds', {'windowId': win['windowId']})[1])}")
                else:
                    info = next(t for t in c.send("Target.getTargets")[1]["targetInfos"] if t["targetId"] == tid)
                    print(f"  {kind}: targetInfo {json.dumps(info)}")
                print(f"  {kind}: Page.captureScreenshot {shot(c, sid)}")
    finally:
        chrome.terminate()
        srv.terminate()
        time.sleep(1)
        chrome.kill()


main()
