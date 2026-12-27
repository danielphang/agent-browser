"""#171 verifier r1: what does a read answer while a back to a slow page is pending, when the page being left has a
beforeunload that holds its main thread? (raw CDP from the test side, not abx)

Usage: uv run --project <abx dir> python pending_probe_v.py <abx project dir> <out.jsonl>
For bu in 0, 1500 ms: abx opens back.html?nostore (2 s, no-store) then bunext.html?bu=<ms> (sets a cookie, so Chrome
must fetch S again) on a throwaway Chrome (9346). On its own page websocket this script sends
Page.navigateToHistoryEntry and then, back to back, Runtime.evaluate of [href, readyState, timeOrigin] in the page's
main world for 4.5 s, logging each answer (or error) with the time it arrived."""
import json
import sys
import time
import urllib.request

from websockets.sync.client import connect

exec(compile(open(__file__.replace("pending_probe_v.py", "repro_v.py")).read().split("www = RUN")[0]
             .replace("TREE, LABEL, OUT = sys.argv[1:4]", "TREE, LABEL, OUT = sys.argv[1], 'pending', sys.argv[2]"),
             "repro_v.py", "exec"))

www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
shutil.copy(HERE / "www-extra" / "bunext.html", www)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www),
                        str(POSTLOG), str(WEB), str(HDRLOG)])
rows = []
try:
    time.sleep(1)
    for ms in (0, 1500):
        start = f"{BASE}/back.html?nostore&pp={ms}"
        abx("open", start)
        abx("open", f"{BASE}/bunext.html?bu={ms}&pp")
        tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())
        ws = next(t["webSocketDebuggerUrl"] for t in tabs if t.get("type") == "page" and "bunext.html" in t["url"])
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
            t0 = time.monotonic()
            r = call("Page.navigateToHistoryEntry", {"entryId": h["entries"][h["currentIndex"] - 1]["id"]})
            rows.append({"bu": ms, "t": round(time.monotonic() - t0, 3), "navigateToHistoryEntry answered": r})
            while time.monotonic() - t0 < 4.5:
                sent = round(time.monotonic() - t0, 3)
                r = call("Runtime.evaluate", {"expression": "[location.href, document.readyState, performance.timeOrigin]",
                                              "returnByValue": True})
                got = round(time.monotonic() - t0, 3)
                rows.append({"bu": ms, "sent": sent, "t": got,
                             **({"error": r["error"]} if "error" in r else {"value": r["result"]["result"].get("value")})})
                time.sleep(0.1)
        rows.append({"bu": ms, "server GETs of S": gets(start[len(BASE):]),
                     "beacons": POSTLOG.read_text().splitlines() if POSTLOG.exists() else []})
finally:
    with open(OUT, "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    print("\n".join(json.dumps(r) for r in rows))
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
