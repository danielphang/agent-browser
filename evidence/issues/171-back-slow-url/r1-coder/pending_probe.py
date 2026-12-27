"""#171 diagnosis (raw CDP from the test side, not abx): what does the page being left answer while a history
navigation to a slow page is pending?

Usage: uv run --project <abx dir> python pending_probe.py <abx project dir> <out.jsonl>
abx opens back.html?nostore&v=pending (2 s, no-store) on a throwaway Chrome (9346) and clicks to back.html?next (which
sets a cookie, so Chrome evicts the no-store page from its back/forward cache). Then this script, on its own page
websocket, creates an isolated world, sends Page.navigateToHistoryEntry and logs, every 0.1 s for 4 s, the answer of
[location.href, document.readyState, performance.timeOrigin] in that world (or the error), plus when
navigateToHistoryEntry answered."""
import json
import sys
import time
import urllib.request

from websockets.sync.client import connect

exec(compile(open(__file__.replace("pending_probe.py", "repro.py")).read().split("srv = subprocess.Popen")[0]
             .replace("TREE, LABEL, OUT = sys.argv[1:4]", "TREE, LABEL, OUT = sys.argv[1], 'pending', sys.argv[2]"),
             "repro.py", "exec"))

srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                        str(RUN / "probe.jsonl"), str(WEB), str(HDRLOG)])
rows = []
try:
    time.sleep(1)
    abx("open", f"{BASE}/back.html?nostore&v=pending")
    s, _ = abx("snapshot")
    abx("click", ref(s.stdout, "link", "Next page"))
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())
    ws = next(t["webSocketDebuggerUrl"] for t in tabs if t.get("type") == "page" and "back.html?next" in t["url"])
    with connect(ws, max_size=None) as c:
        n = [0]

        def call(method, params=None):
            n[0] += 1
            c.send(json.dumps({"id": n[0], "method": method, "params": params or {}}))
            while True:
                m = json.loads(c.recv())
                if m.get("id") == n[0]:
                    return m

        h = call("Page.getNavigationHistory")["result"]
        frame = call("Page.getFrameTree")["result"]["frameTree"]["frame"]["id"]
        ctx = call("Page.createIsolatedWorld", {"frameId": frame, "worldName": "probe171"})["result"]["executionContextId"]
        t0 = time.monotonic()
        r = call("Page.navigateToHistoryEntry", {"entryId": h["entries"][h["currentIndex"] - 1]["id"]})
        rows.append({"t": round(time.monotonic() - t0, 3), "navigateToHistoryEntry answered": r})
        while time.monotonic() - t0 < 4:
            r = call("Runtime.evaluate", {"expression": "[location.href, document.readyState, performance.timeOrigin]",
                                          "contextId": ctx, "returnByValue": True})
            if "error" in r:
                rows.append({"t": round(time.monotonic() - t0, 3), "error": r["error"]})
                with __import__("contextlib").suppress(Exception):
                    ctx = call("Page.createIsolatedWorld", {"frameId": frame, "worldName": "probe171"})["result"]["executionContextId"]
            else:
                rows.append({"t": round(time.monotonic() - t0, 3), "value": r["result"]["result"].get("value")})
            time.sleep(0.1)
finally:
    with open(OUT, "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    print("\n".join(json.dumps(r) for r in rows))
    print("GETs of the previous page:", gets("/back.html?nostore&v=pending"))
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
