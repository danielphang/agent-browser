"""#289 spike: how a tab whose renderer crashed, and a tab blocked by a JS alert the page opened outside any abx act,
answer each CDP method abx may send, on a fresh session (as each abx command attaches anew). Raw CDP, test code only.
Throwaway Chrome on port 9556 (argv[1]: headed | headless), scratch profile, local server on 127.0.0.1:8899.
Never touches 9222 or any real profile."""
import json
import pathlib
import queue
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

from websockets.sync.client import connect

MODE = sys.argv[1] if len(sys.argv) > 1 else "headed"
PORT, WEB = 9556, 8899
ROOT = pathlib.Path(__file__).resolve().parents[5]
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i289-spike-"))
BASE = f"http://127.0.0.1:{WEB}"


class C:
    def __init__(self, url):
        self.ws, self.id, self.res, self.ev = connect(url, max_size=None), 0, {}, queue.Queue()
        threading.Thread(target=self.reader, daemon=True).start()

    def reader(self):
        from contextlib import suppress
        with suppress(Exception):
            self._read()

    def _read(self):
        for raw in self.ws:
            m = json.loads(raw)
            if "id" in m:
                self.res[m["id"]] = m
            else:
                self.ev.put(m)
                if m["method"].startswith(("Inspector.", "Page.javascriptDialog")):
                    print(f"  [event] {m['method']} session={m.get('sessionId')}", flush=True)

    def send(self, method, params=None, sid=None, timeout=4.0):
        self.id += 1
        mid = self.id
        msg = {"id": mid, "method": method, "params": params or {}}
        if sid:
            msg["sessionId"] = sid
        t0 = time.time()
        self.ws.send(json.dumps(msg))
        while time.time() - t0 < timeout:
            if mid in self.res:
                r = self.res[mid]
                return round(time.time() - t0, 3), r.get("result", r.get("error"))
            time.sleep(0.01)
        return round(time.time() - t0, 3), "TIMEOUT"


def short(v):
    s = json.dumps(v)
    return s if len(s) < 160 else s[:160] + "…"


def target(c, tid):
    return next(t for t in c.send("Target.getTargets")[1]["targetInfos"] if t["targetId"] == tid)


def probe(c, tid, label):
    print(f"--- {label}: fresh session")
    sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
    print(f"  fresh session={sid}")
    time.sleep(0.5)
    print("  Target.getTargets (this target):", short(target(c, tid)))
    for method, params in [("Page.getNavigationHistory", {}), ("Page.getLayoutMetrics", {}),
                           ("Page.captureScreenshot", {"format": "png"}),
                           ("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"}),
                           ("Emulation.setFocusEmulationEnabled", {"enabled": True}), ("Page.enable", {})]:
        dt, r = c.send(method, params, sid)
        if method == "Page.captureScreenshot" and isinstance(r, dict) and "data" in r:
            r = {"data": f"<{len(r['data'])} b64 chars>"}
        print(f"  {method}: {dt:.3f}s {short(r)}")
    return sid


def main():
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                            str(RUN / "probe.jsonl"), str(WEB)])
    flags = [f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}", "--no-first-run",
             "--no-default-browser-check"] + (["--headless=new"] if MODE == "headless" else [])
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", *flags, "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                ver = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1).read())
                break
            except OSError:
                time.sleep(0.2)
        print(f"mode={MODE} chrome={ver['Browser']}")
        c = C(ver["webSocketDebuggerUrl"])

        def new_tab(path):
            tid = c.send("Target.createTarget", {"url": "about:blank"})[1]["targetId"]
            sid = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
            print(f"  first session={sid}; navigate {path}:", short(c.send("Page.navigate", {"url": BASE + path}, sid)))
            time.sleep(1.5)
            return tid, sid

        print("=== CRASH: renderer of a tab on page2.html crashed (Page.crash, test-only)")
        tid, sid = new_tab("/page2.html?tag=crash")
        print("  Page.crash:", short(c.send("Page.crash", {}, sid, timeout=2)))
        time.sleep(1.0)
        sid2 = probe(c, tid, "crashed tab")
        dt, r = c.send("Page.navigate", {"url": BASE + "/index.html?tag=after", "transitionType": "typed"}, sid2,
                       timeout=10)
        print(f"  Page.navigate after crash: {dt:.3f}s {short(r)}")
        time.sleep(1.5)
        sid3 = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
        ctx = c.send("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"}, sid3)
        print("  createIsolatedWorld after navigate:", short(ctx))
        if isinstance(ctx[1], dict) and "executionContextId" in ctx[1]:
            print("  location.href after navigate:", short(c.send("Runtime.evaluate", {
                "expression": "location.href", "contextId": ctx[1]["executionContextId"], "returnByValue": True}, sid3)))

        print("=== DIALOG: alert the page opened while no session had Page enabled")
        tid, sid = new_tab("/jsdialog.html?tag=dlg")
        print("  page alert in 200 ms (main-world eval, test-only):", short(c.send(
            "Runtime.evaluate", {"expression": "setTimeout(() => alert('left open'), 200); 1"}, sid)))
        c.send("Target.detachFromTarget", {"sessionId": sid})
        time.sleep(1.5)
        sid2 = probe(c, tid, "dialog-blocked tab")
        dt, r = c.send("Page.navigate", {"url": BASE + "/index.html?tag=afterdlg", "transitionType": "typed"}, sid2,
                       timeout=10)
        print(f"  Page.navigate with the alert open: {dt:.3f}s {short(r)}")
        time.sleep(2)
        print("  Target.getTargets after navigate:", short(target(c, tid)))
        sid3 = c.send("Target.attachToTarget", {"targetId": tid, "flatten": True})[1]["sessionId"]
        ctx = c.send("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"}, sid3)
        print("  createIsolatedWorld after navigate:", short(ctx))
        if isinstance(ctx[1], dict) and "executionContextId" in ctx[1]:
            print("  location.href after navigate:", short(c.send("Runtime.evaluate", {
                "expression": "location.href", "contextId": ctx[1]["executionContextId"], "returnByValue": True}, sid3)))
        events = []
        while not c.ev.empty():
            events.append(c.ev.get()["method"])
        print("  events seen:", sorted(set(events)))
    finally:
        chrome.terminate()
        srv.terminate()
        time.sleep(1)
        chrome.kill()


main()
