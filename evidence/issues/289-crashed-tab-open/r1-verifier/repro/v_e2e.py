"""#289 r1 verifier: the real abx CLI of the tree in argv[1] (its abx/ project) against a throwaway HEADED Chrome on
port 9557 (temp profile, ABX_PORT/ABX_HOME only) and this worktree's stealth-check/www on 127.0.0.1:8897. Test code
(not abx) crashes or kills renderers and reads page state over its own CDP websocket. Never touches 9222/9335.

P1 crash (Page.crash), same site: snapshot, back, open the probe page on the same host, snapshot, probe rows.
P2 busy page (a 24 s main-world loop, no dialog): `open` during the loop; then the page's own focus/visibility log.
P3 alert in a BACKGROUND tab: the agent tab raises an alert during `wait` while another tab is in front in its window;
   then `open` must still hand off (alert up, no navigation).
P4 renderer processes SIGKILLed (an out-of-memory kill, not Page.crash): snapshot, then open."""
import gzip
import json
import os
import pathlib
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request

from websockets.sync.client import connect

TREE = pathlib.Path(sys.argv[1])
WWW = pathlib.Path(__file__).resolve().parents[5] / "stealth-check"
PORT, WEB = 9557, 8897
BASE = f"http://127.0.0.1:{WEB}"
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i289-v-"))
HOME = RUN / "home"
HDRLOG, PROBE = RUN / "headers.jsonl", RUN / "probe.jsonl"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {"ABX_PORT": str(PORT), "ABX_HOME": str(HOME)}
T0 = time.time()


def say(*a):
    print(f"[{time.time() - T0:6.1f}]", *a, flush=True)


def abx(agent, *a):
    t = time.time()
    p = subprocess.run(["uv", "run", "--project", str(TREE / "abx"), "abx", *a], env=ENV | {"ABX_AGENT": agent},
                       capture_output=True, text=True, timeout=300)
    say(f"[{agent}] $ abx {' '.join(a)}   [exit {p.returncode}, {time.time() - t:.1f}s]")
    for line in p.stdout.strip().splitlines()[:3]:
        print("     out:", line[:200])
    for line in p.stderr.strip().splitlines()[-2:]:
        print("     err:", line[:200])
    return p


def targets():
    return json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())


def tab(agent):
    tid = json.loads((HOME / "agents" / f"{agent}.json").read_text())["targetId"]
    return tid, next((t for t in targets() if t["id"] == tid), {})


def cdp(ws_url, method, params=None, wait=5.0):
    """One call on a fresh websocket (test code). Returns the result, the error, or 'TIMEOUT'."""
    with connect(ws_url, max_size=None, open_timeout=5) as c:
        c.send(json.dumps({"id": 1, "method": method, "params": params or {}}))
        end = time.time() + wait
        while time.time() < end:
            try:
                m = json.loads(c.recv(timeout=max(0.05, end - time.time())))
            except TimeoutError:
                break
            if m.get("id") == 1:
                return m.get("result", m.get("error"))
        return "TIMEOUT"


def page_ws(tid):
    return f"ws://127.0.0.1:{PORT}/devtools/page/{tid}"


def browser_ws():
    return json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=5).read())[
        "webSocketDebuggerUrl"]


def requested(path):
    return any(json.loads(line)["path"] == path for line in HDRLOG.read_text().splitlines())


def probe_rows(tag):
    rows = [json.loads(line) for line in PROBE.read_text().splitlines() if line.strip()] if PROBE.exists() else []
    return [r for r in rows if r.get("tag") == tag]


def close(tid):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/close/{tid}", timeout=5).read()
    except OSError:
        pass


srv = subprocess.Popen([sys.executable, str(WWW / "server.py"), str(WWW / "www"), str(PROBE), str(WEB), str(HDRLOG)])
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}", "--no-first-run",
                           "--no-default-browser-check", "about:blank"], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL)
try:
    for _ in range(150):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1)
            urllib.request.urlopen(BASE + "/page2.html", timeout=1)
            break
        except OSError:
            time.sleep(0.2)
    HDRLOG.write_text("")
    ver = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=5).read())["Browser"]
    print(f"tree={TREE} chrome={ver} (headed) port={PORT} www={WWW / 'www'} run={RUN}")

    print("\n=== P1 crash (Page.crash), then commands; open a probe page on the SAME host")
    abx("v1", "open", BASE + "/page2.html?tag=v1before")
    tid, info = tab("v1")
    say("(harness) Page.crash ->", cdp(page_ws(tid), "Page.crash", wait=1.0))
    say("(harness) screenshot of the crashed tab ->", str(cdp(page_ws(tid), "Page.captureScreenshot", wait=2.0))[:80])
    abx("v1", "snapshot")
    abx("v1", "back")
    abx("v1", "open", BASE + "/index.html?tag=v1after")
    abx("v1", "snapshot")
    say(f"server got /index.html?tag=v1after: {requested('/index.html?tag=v1after')}; tab url now {tab('v1')[1].get('url')}")
    time.sleep(1.5)
    for r in probe_rows("v1after")[-3:]:
        print(f"     probe v1after: t={r.get('t')} outer={r.get('outer')} inner={r.get('inner')} vis={r.get('vis')} "
              f"focus={r.get('focus')} cdpEver={r.get('cdpEver')} webdriver={r.get('webdriver')}")
    close(tid)

    print("\n=== P2 busy page (main-world loop 24 s, no dialog): open during the loop; page's focus/visibility log")
    abx("v2", "open", BASE + "/page2.html?tag=v2busy")
    tid, _ = tab("v2")
    js = ("window.__ev=[];['focus','blur'].forEach(t=>addEventListener(t,()=>__ev.push([t,Date.now(),"
          "document.visibilityState])));document.addEventListener('visibilitychange',()=>__ev.push(['vis',Date.now(),"
          "document.visibilityState]));window.__start=[Date.now(),document.visibilityState,document.hasFocus()];"
          "setTimeout(()=>{const e=Date.now()+24000;while(Date.now()<e){}; __ev.push(['loopend',Date.now(),"
          "document.visibilityState])},300);1")
    say("(harness) install listeners + loop ->", cdp(page_ws(tid), "Runtime.evaluate", {"expression": js}))
    t_loop = time.time()
    time.sleep(1.5)  # the loop has started (it starts 0.3 s after the install)
    abx("v2", "open", BASE + "/page2.html?tag=v2after")
    time.sleep(max(0.0, 27 - (time.time() - t_loop)))
    r = cdp(page_ws(tid), "Runtime.evaluate", {"expression": "JSON.stringify([__start,__ev,location.href])",
                                                "returnByValue": True}, wait=5)
    say("(harness) page log after the loop ->", json.dumps(r)[:600])
    say(f"server got /page2.html?tag=v2after: {requested('/page2.html?tag=v2after')}")
    close(tid)

    print("\n=== P3 alert raised during `wait` while ANOTHER tab is in front in the agent's window; then open")
    abx("v3", "open", BASE + "/latealert.html")
    tid, _ = tab("v3")
    # the browser puts a newWindow:false tab in the last active window, so make the agent's window that first
    say("(harness) activate the agent tab ->", cdp(browser_ws(), "Target.activateTarget", {"targetId": tid}))
    fg = cdp(browser_ws(), "Target.createTarget", {"url": BASE + "/page2.html?tag=v3front", "newWindow": False,
                                                   "background": False})
    say("(harness) createTarget in front ->", fg)
    for t_ in (tid, (fg or {}).get("targetId")):
        say("(harness) window of", t_, "->", cdp(browser_ws(), "Browser.getWindowForTarget", {"targetId": t_}))
    abx("v3", "wait", "--text", "never on this page", "--timeout", "8")
    say(f"after wait: agent tab title={tab('v3')[1].get('title')!r}")
    abx("v3", "open", BASE + "/page2.html?tag=v3after")
    _, info = tab("v3")
    say(f"tab after: url={info.get('url')} title={info.get('title')!r}; "
        f"server got /page2.html?tag=v3after: {requested('/page2.html?tag=v3after')}")
    close(tid)
    if isinstance(fg, dict) and "targetId" in fg:
        close(fg["targetId"])

    print("\n=== P4 renderer processes SIGKILLed (as an out-of-memory kill), not Page.crash")
    abx("v4", "open", BASE + "/page2.html?tag=v4before")
    tid, _ = tab("v4")
    kids = subprocess.run(["pgrep", "-P", str(chrome.pid)], capture_output=True, text=True).stdout.split()
    renderers = [int(p) for p in kids if "--type=renderer" in subprocess.run(
        ["ps", "-o", "command=", "-p", p], capture_output=True, text=True).stdout]
    say(f"(harness) SIGKILL renderer pids of this Chrome: {renderers}")
    for p in renderers:
        os.kill(p, signal.SIGKILL)
    time.sleep(1.5)
    say("(harness) screenshot of the killed tab ->", str(cdp(page_ws(tid), "Page.captureScreenshot", wait=2.0))[:80])
    abx("v4", "snapshot")
    abx("v4", "open", BASE + "/index.html?tag=v4after")
    abx("v4", "snapshot")
    say(f"server got /index.html?tag=v4after: {requested('/index.html?tag=v4after')}; tab url now {tab('v4')[1].get('url')}")
    time.sleep(1.5)
    for r in probe_rows("v4after")[-2:]:
        print(f"     probe v4after: t={r.get('t')} outer={r.get('outer')} inner={r.get('inner')} vis={r.get('vis')} "
              f"focus={r.get('focus')} cdpEver={r.get('cdpEver')}")

    rows = [json.loads(line) for f in HOME.glob("runs/*/actions.jsonl") for line in f.read_text().splitlines()]
    print("\n-- actions.jsonl:", json.dumps([(r.get("agent", ""), r["command"], r["result"][:50], r["duration_s"])
                                           for r in rows]))
    with open(PROBE, "rb") as f, gzip.open(RUN / "probe.jsonl.gz", "wb") as g:
        g.write(f.read())
finally:
    chrome.terminate()
    srv.terminate()
    time.sleep(1)
    chrome.kill()
