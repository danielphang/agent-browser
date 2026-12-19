"""#289 spike 5: the integration run's probe saw window.outerWidth/outerHeight 0x0 (A4, a headless trait) on the page
`open` loaded into a crashed tab (r1-coder/it/probe-abx.jsonl, tag crashopen). Which order of focus emulation and
Page.enable gives that page the window size a normal load has? Raw CDP, test code only. Headed throwaway Chrome on 9556
launched as abx does (open -na), a background window per tab (Target.createTarget newWindow, focus false), local
server on 127.0.0.1:8899. Reads [outerWidth, outerHeight, innerWidth, visibilityState, hasFocus] in the isolated world.
  normal        : no crash; focus emulation + Page.enable, then Page.navigate (abx's usual act)
  crash-none    : crash; fresh session; Page.navigate only (the r1 branch)
  crash-after   : crash; fresh session; Page.navigate, then focus emulation + Page.enable at once
  crash-settled : crash; fresh session; Page.navigate, wait 1.5 s, then focus emulation + Page.enable"""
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
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i289-outer-"))
BASE = f"http://127.0.0.1:{WEB}"
READ = "[outerWidth, outerHeight, innerWidth, document.visibilityState, document.hasFocus()]"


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
                return r.get("result", r.get("error"))
            time.sleep(0.01)
        return "TIMEOUT"


def main():
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                            str(RUN / "probe.jsonl"), str(WEB)])
    subprocess.run(["open", "-na", "Google Chrome", "--args", f"--user-data-dir={RUN / 'profile'}",
                    f"--remote-debugging-port={PORT}", "--remote-debugging-address=127.0.0.1", "--no-first-run",
                    "--no-default-browser-check"], check=True)
    try:
        for _ in range(100):
            try:
                ver = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1).read())
                break
            except OSError:
                time.sleep(0.2)
        print(f"chrome={ver['Browser']}")
        c = C(ver["webSocketDebuggerUrl"])

        def ready(sid):
            return [c.send("Emulation.setFocusEmulationEnabled", {"enabled": True}, sid), c.send("Page.enable", {}, sid)]

        def read(tid):
            sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})["sessionId"]
            ctx = c.send("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"}, sid)
            if not isinstance(ctx, dict) or "executionContextId" not in ctx:
                return ctx
            r = c.send("Runtime.evaluate", {"expression": READ, "contextId": ctx["executionContextId"],
                                            "returnByValue": True}, sid)
            c.send("Target.detachFromTarget", {"sessionId": sid})
            return r["result"]["value"]

        for variant in ("normal", "crash-none", "crash-after", "crash-settled"):
            print(f"=== {variant}")
            tid = c.send("Target.createTarget", {"url": "about:blank", "newWindow": True, "focus": False})["targetId"]
            sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})["sessionId"]
            ready(sid)
            c.send("Page.navigate", {"url": f"{BASE}/page2.html?tag={variant}"}, sid)
            time.sleep(1.5)
            print(f"  before: {read(tid)}")
            c.send("Target.detachFromTarget", {"sessionId": sid})
            sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})["sessionId"]
            if variant == "normal":
                ready(sid)
            else:
                c.send("Page.crash", {}, sid, timeout=1)
                time.sleep(1.0)
                c.send("Target.detachFromTarget", {"sessionId": sid})
                sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})["sessionId"]
            c.send("Page.navigate", {"url": f"{BASE}/index.html?tag={variant}", "transitionType": "typed"}, sid)
            if variant == "crash-after":
                print(f"  ready right after the navigate: {ready(sid)}")
            for t in (0.3, 1.5):
                time.sleep(t)
                if variant == "crash-settled" and t == 1.5:
                    print(f"  ready 1.8 s after the navigate: {ready(sid)}")
                    time.sleep(0.3)
                print(f"  new page, ~{t if t < 1 else 2.1} s after the navigate: {read(tid)}")
            c.send("Target.detachFromTarget", {"sessionId": sid})
            time.sleep(0.5)
            print(f"  after this session detached: {read(tid)}")
    finally:
        srv.terminate()
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)


main()
