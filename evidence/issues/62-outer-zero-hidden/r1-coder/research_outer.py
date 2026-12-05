#!/usr/bin/env python3
"""#62 research: in which window states does a headful page report outerWidth/outerHeight = 0?

Throwaway Chrome (own profile, port 9348) + the local probe site (stealth-check/www on 8782). No real website.
Samples [outerWidth, outerHeight], [innerWidth, innerHeight], visibilityState, hasFocus() in page A at several delays
after each step. Conditions: fresh load, reloads, navigations, A as a background tab, A's window minimised, A's
window covered by a second window of the same size (occluded, not minimised), and after each is undone.
This is test code: it uses raw CDP (Runtime.evaluate, Browser.*, Target.*) that abx itself does not.
Usage: uv run --project abx python research_outer.py <outdir>
"""
import itertools, json, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from websockets.sync.client import connect

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
CDP, WEB = 9348, 8782
URL = f"http://127.0.0.1:{WEB}/index.html"
PROFILE = Path(tempfile.mkdtemp(prefix="abx-r62-"))
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"),
                        str(OUT / "probe-log.jsonl"), str(WEB)])
ch = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", f"--user-data-dir={PROFILE}",
                       f"--remote-debugging-port={CDP}", "--remote-debugging-address=127.0.0.1", "--no-first-run",
                       "--no-default-browser-check", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ids = itertools.count(1)


def get(path):
    return json.loads(urllib.request.urlopen(f"http://127.0.0.1:{CDP}{path}", timeout=2).read())


def call(c, method, **params):
    i = next(ids)
    c.send(json.dumps({"id": i, "method": method, "params": params}))
    while True:
        m = json.loads(c.recv())
        if m.get("id") == i:
            if "error" in m:
                raise RuntimeError(f"{method}: {m['error']}")
            return m.get("result", {})


EXPR = ("JSON.stringify({outer:[outerWidth,outerHeight],inner:[innerWidth,innerHeight],"
        "vis:document.visibilityState,focus:document.hasFocus(),url:location.search})")


def sample(page, cond, delays=(0.05, 0.5, 2.0)):
    t0 = time.time()
    for d in delays:
        time.sleep(max(0, t0 + d - time.time()))
        try:
            r = json.loads(call(page, "Runtime.evaluate", expression=EXPR, returnByValue=True)["result"]["value"])
        except (RuntimeError, KeyError) as e:  # mid-navigation: context gone
            r = {"error": str(e)}
        print(json.dumps({"cond": cond, "after_s": d, **r}), flush=True)


def nav(page, tag):
    call(page, "Page.navigate", url=f"{URL}?tag={tag}")


for _ in range(100):
    try:
        if any(t["type"] == "page" for t in get("/json/list")):
            break
    except OSError:
        pass
    time.sleep(0.2)
a = next(t for t in get("/json/list") if t["type"] == "page")
try:
    with connect(get("/json/version")["webSocketDebuggerUrl"], max_size=None) as br, \
         connect(a["webSocketDebuggerUrl"], max_size=None) as pa:
        win = call(br, "Browser.getWindowForTarget", targetId=a["id"])
        print(json.dumps({"windowA": win}), flush=True)
        call(br, "Target.activateTarget", targetId=a["id"])

        nav(pa, "fresh"); sample(pa, "1 fresh load")
        call(pa, "Page.reload"); sample(pa, "2 reload #1")
        call(pa, "Page.reload"); sample(pa, "3 reload #2")
        nav(pa, "nav2"); sample(pa, "4 navigate again")

        tab = call(br, "Target.createTarget", url="about:blank")["targetId"]
        sample(pa, "5 A is a background tab")
        nav(pa, "bgnav"); sample(pa, "6 navigate while background tab")
        call(br, "Target.closeTarget", targetId=tab); call(br, "Target.activateTarget", targetId=a["id"])
        sample(pa, "7 A foreground again")

        call(br, "Browser.setWindowBounds", windowId=win["windowId"], bounds={"windowState": "minimized"})
        sample(pa, "8 window minimised")
        nav(pa, "minnav"); sample(pa, "9 navigate while minimised")
        call(br, "Browser.setWindowBounds", windowId=win["windowId"], bounds={"windowState": "normal"})
        call(br, "Target.activateTarget", targetId=a["id"])
        sample(pa, "10 restored")

        b = call(br, "Target.createTarget", url="about:blank", newWindow=True)["targetId"]
        wb = call(br, "Browser.getWindowForTarget", targetId=b)["windowId"]
        call(br, "Browser.setWindowBounds", windowId=wb, bounds=win["bounds"])
        call(br, "Target.activateTarget", targetId=b)
        print(json.dumps({"windowB_over_A": call(br, "Browser.getWindowForTarget", targetId=b)}), flush=True)
        sample(pa, "11 A covered by window B (occluded)", delays=(0.05, 0.5, 2.0, 5.0))
        nav(pa, "occnav"); sample(pa, "12 navigate while occluded", delays=(0.05, 0.5, 2.0, 5.0))
        call(pa, "Page.reload"); sample(pa, "13 reload while occluded")
        call(br, "Target.closeTarget", targetId=b); call(br, "Target.activateTarget", targetId=a["id"])
        sample(pa, "14 B closed, A uncovered")
        call(pa, "Page.reload"); sample(pa, "15 reload after uncovered")
finally:
    ch.terminate(); srv.terminate(); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
