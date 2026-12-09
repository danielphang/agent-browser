"""#289 spike 2: after a renderer crash, when do focus emulation and Page.enable reach the new document? A fresh session
on the crashed tab (as each abx command attaches anew) tries three orders, then reads document.hasFocus() in the new
page (the window is a background one, as the agent's is, so it reads false without focus emulation) and whether the
session got Page events. Also: does Page.captureScreenshot fail fast only on the crashed tab (a live page answers it)?
Raw CDP, test code only. Throwaway headed Chrome on 9556, scratch profile, local server on 127.0.0.1:8899."""
import json
import pathlib
import queue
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
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i289-spike2-"))
BASE = f"http://127.0.0.1:{WEB}"


class C:
    def __init__(self, url):
        self.ws, self.id, self.res, self.ev = connect(url, max_size=None), 0, {}, []
        threading.Thread(target=self.reader, daemon=True).start()

    def reader(self):
        with suppress(Exception):
            for raw in self.ws:
                m = json.loads(raw)
                if "id" in m:
                    self.res[m["id"]] = m
                else:
                    self.ev.append(m)

    def post(self, method, params=None, sid=None):
        self.id += 1
        msg = {"id": self.id, "method": method, "params": params or {}}
        if sid:
            msg["sessionId"] = sid
        self.ws.send(json.dumps(msg))
        return self.id

    def send(self, method, params=None, sid=None, timeout=4.0):
        mid, t0 = self.post(method, params, sid), time.time()
        while time.time() - t0 < timeout:
            if mid in self.res:
                r = self.res[mid]
                return round(time.time() - t0, 3), r.get("result", r.get("error"))
            time.sleep(0.01)
        return round(time.time() - t0, 3), "TIMEOUT"


def short(v):
    s = json.dumps(v)
    return s if len(s) < 200 else s[:200] + "…"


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

        def has_focus(tid):
            sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
            ctx = c.send("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"}, sid)[1]["executionContextId"]
            return c.send("Runtime.evaluate", {"expression": "[location.href, document.hasFocus()]",
                                               "contextId": ctx, "returnByValue": True}, sid)[1]["result"]["value"]

        def crashed_tab(tag):
            tid = c.send("Target.createTarget", {"url": "about:blank", "newWindow": True, "focus": False})[1]["targetId"]
            sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
            c.send("Page.navigate", {"url": f"{BASE}/page2.html?tag={tag}"}, sid)
            time.sleep(1.5)
            print(f"  live page before the crash, hasFocus (no emulation): {has_focus(tid)}")
            dt, shot = c.send("Page.captureScreenshot", {"format": "png"}, sid)
            print(f"  live page: Page.captureScreenshot {dt:.3f}s "
                  f"{'<png ' + str(len(shot['data'])) + ' b64 chars>' if isinstance(shot, dict) and 'data' in shot else short(shot)}")
            c.send("Page.crash", {}, sid, timeout=1)
            time.sleep(1.0)
            fresh = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
            return tid, fresh

        def navigate(tid, sid, tag):
            dt, r = c.send("Page.navigate", {"url": f"{BASE}/index.html?tag={tag}", "transitionType": "typed"}, sid,
                           timeout=10)
            print(f"  Page.navigate: {dt:.3f}s {short(r)}")
            time.sleep(2)

        def page_events(sid):
            return sorted({e["method"] for e in c.ev if e.get("sessionId") == sid and e["method"].startswith("Page.")})

        for variant in ("none", "post-before", "await-after"):
            print(f"=== variant {variant}")
            tid, sid = crashed_tab(variant)
            dt, r = c.send("Page.captureScreenshot", {"format": "png"}, sid, timeout=2)
            print(f"  crashed: Page.captureScreenshot {dt:.3f}s {short(r)}")
            ids = []
            if variant == "post-before":
                ids = [c.post("Emulation.setFocusEmulationEnabled", {"enabled": True}, sid), c.post("Page.enable", {}, sid)]
            navigate(tid, sid, variant)
            if variant == "await-after":
                for m in ("Emulation.setFocusEmulationEnabled", "Page.enable"):
                    print(f"  after navigate {m}: {short(c.send(m, {'enabled': True} if 'Emulation' in m else {}, sid))}")
                time.sleep(0.5)
            if ids:
                print(f"  answers to the posted ids after the navigate: {[short(c.res.get(i)) for i in ids]}")
            print(f"  new page [href, hasFocus]: {has_focus(tid)}")
            print(f"  Page events on the fresh session: {page_events(sid)}")
    finally:
        chrome.terminate()
        srv.terminate()
        time.sleep(1)
        chrome.kill()


main()
