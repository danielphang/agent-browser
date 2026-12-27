"""#171 fix wave 1 prototype: what can tell `back` that Chrome has committed (or dropped) the history navigation?

Usage: uv run --project <abx dir> python entry_probe.py <abx project dir> <out.jsonl>
Same harness as ../r1-verifier/repro_v.py (throwaway Chrome on 9346, this branch's server.py on 8786 serving
stealth-check/www plus ../r1-verifier/www-extra). abx opens S then the page being left L; on L's own page websocket
this script sends Page.navigateToHistoryEntry and then, every 100 ms for 5 s, Page.getNavigationHistory (currentIndex)
and, in an abx-style isolated world, [performance.timeOrigin, location.href, typeof navigation,
navigation.currentEntry && navigation.currentEntry.key], logging each answer with the time it arrived. Cases:
  plain:     L = back.html?next (sets a cookie: S is fetched again, 2 s)
  mainbu:    L = bunext.html?bu=1500 (main-frame beforeunload holds 1.5 s; V2)
  framebu:   L = bunextfr.html?bu=1500 (cross-site iframe's beforeunload holds 1.5 s; V1)
  samepush:  L = back.html?next after history.pushState(.., location.href) in the page: back is same-document, same URL
  leave:     L = leaveguard.html after a click on it: "Leave site?" opens, dismissed after 0.5 s; back is dropped
  opaque:    S and L are data: URLs (opaque origin), only when named: `... <out.jsonl> opaque`
Cases to run may follow <out.jsonl>; with none, all but opaque (the first run, entry-probe.jsonl).
"""
import json
import sys
import time
import urllib.request

from websockets.sync.client import connect

V = __file__.replace("rf1-coder/entry_probe.py", "r1-verifier/repro_v.py")
exec(compile(open(V).read().split("www = RUN")[0]
             .replace("TREE, LABEL, OUT = sys.argv[1:4]", "TREE, LABEL, OUT = sys.argv[1], 'entry', sys.argv[2]")
             .replace('HERE = pathlib.Path(__file__).resolve().parent', f'HERE = pathlib.Path({V!r}).resolve().parent'),
             V, "exec"))

ENTRY = ("[performance.timeOrigin, location.href, typeof navigation, "
         "typeof navigation == 'object' && navigation.currentEntry && navigation.currentEntry.key]")
www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
for extra in (HERE / "www-extra").glob("*"):
    shutil.copy(extra, www)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www), str(POSTLOG), str(WEB),
                        str(HDRLOG)])
rows = []


def probe(case, start, left, prep=None):
    abx("open", start)
    abx("open", left)
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())
    tab = next(t for t in tabs if t.get("type") == "page" and t["url"] == left)
    with connect(tab["webSocketDebuggerUrl"], max_size=None) as c:
        n, t0 = [0], [time.monotonic()]

        def call(method, params=None):
            n[0] += 1
            mid = n[0]
            c.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                m = json.loads(c.recv())
                if m.get("method") == "Page.javascriptDialogOpening":
                    rows.append({"case": case, "t": round(time.monotonic() - t0[0], 3), "dialog": m["params"]["type"]})
                    time.sleep(0.5)
                    n[0] += 1
                    c.send(json.dumps({"id": n[0], "method": "Page.handleJavaScriptDialog",
                                       "params": {"accept": False}}))
                    rows.append({"case": case, "t": round(time.monotonic() - t0[0], 3), "dialog": "dismissed"})
                if m.get("id") == mid:
                    return m

        def world():
            return call("Page.createIsolatedWorld", {"frameId": tab["id"], "worldName": "abx"})["result"][
                "executionContextId"]

        call("Page.enable")
        if prep:
            prep(call)
        ctx = world()
        before = call("Runtime.evaluate", {"expression": ENTRY, "returnByValue": True, "contextId": ctx})
        h = call("Page.getNavigationHistory")["result"]
        rows.append({"case": case, "before": before["result"]["result"].get("value"),
                     "currentIndex": h["currentIndex"], "entries": [e["url"] for e in h["entries"]]})
        t0[0] = time.monotonic()
        r = call("Page.navigateToHistoryEntry", {"entryId": h["entries"][h["currentIndex"] - 1]["id"]})
        rows.append({"case": case, "t": round(time.monotonic() - t0[0], 3), "navigateToHistoryEntry": r})
        while time.monotonic() - t0[0] < 5:
            sent = round(time.monotonic() - t0[0], 3)
            idx = call("Page.getNavigationHistory")["result"]["currentIndex"]
            got_idx = round(time.monotonic() - t0[0], 3)
            if ctx is None:
                ctx = world()
            r = call("Runtime.evaluate", {"expression": ENTRY, "returnByValue": True, "contextId": ctx})
            if "error" in r:
                ctx = None
            rows.append({"case": case, "sent": sent, "currentIndex": idx, "t_index": got_idx,
                         "t_read": round(time.monotonic() - t0[0], 3),
                         **({"error": r["error"]["message"]} if "error" in r else
                            {"read": r["result"]["result"].get("value")})})
            time.sleep(0.1)


def same_url_push(call):
    call("Runtime.evaluate", {"expression": "history.pushState({n: 1}, '', location.href)"})


def activate(call):
    for kind in ("mousePressed", "mouseReleased"):
        call("Input.dispatchMouseEvent", {"type": kind, "x": 40, "y": 40, "button": "left", "clickCount": 1})


CASES = {
    "plain": (f"{BASE}/back.html?nostore&ep=plain", f"{BASE}/back.html?next", None),
    "mainbu": (f"{BASE}/back.html?nostore&ep=mainbu", f"{BASE}/bunext.html?bu=1500&ep", None),
    "framebu": (f"{BASE}/back.html?nostore&ep=framebu", f"{BASE}/bunextfr.html?bu=1500&ep", None),
    "samepush": (f"{BASE}/back.html?ep=samepush", f"{BASE}/back.html?next&ep=samepush", same_url_push),
    "leave": (f"{BASE}/back.html?ep=leave", f"{BASE}/leaveguard.html?ep", activate),
    "opaque": ("data:text/html,<title>Opaque one</title>one", "data:text/html,<title>Opaque two</title>two", None),
}
try:
    time.sleep(1)
    for case in sys.argv[3:] or [c for c in CASES if c != "opaque"]:
        start, left, prep = CASES[case]
        probe(case, start, left, prep=prep)
finally:
    with open(OUT, "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    print("\n".join(json.dumps(r) for r in rows))
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
