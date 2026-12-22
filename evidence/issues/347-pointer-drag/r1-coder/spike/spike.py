"""#347 spike: what a pointer drag (CDP Input.dispatchMouseEvent only, buttons=1 during the moves) does on a plain
box, an HTML5 draggable=true box, a link and an image, in a throwaway Chrome launched by abx.

    uv run --project abx python <this file> <worktree> <out dir>

Ports: CDP 9340, web 8780 (lane A's ad hoc range). For each element: `abx open` links.html, move to the element's
centre, press, 25 moves of 6 px to the right with buttons=1 (12 ms apart), release, then wait 1.5 s. Each CDP call
gets 4 s; a call that times out is logged. Then the page's event log (window.LOG, read in the main world over the
harness's own CDP session: test code, not abx), its URL, and the tabs open."""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path.insert(0, str(root / "abx"))
from abx.cdp import CDP  # noqa: E402

CDP_PORT, WEB_PORT = 9340, 8780
scratch = Path(tempfile.gettempdir()) / f"abx-spike-347-{int(time.time())}"
env = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(scratch / "profile"), ABX_HOME=str(scratch / "home"),
           ABX_PACE="0", ABX_AGENT="spike")
base = f"http://127.0.0.1:{WEB_PORT}"
www = out / "www"


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(root / "abx"), "abx", *a], env=env, capture_output=True,
                       text=True, cwd=root)
    return p.returncode, p.stdout.strip()


async def run(log):
    import urllib.request
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for el in ["plain", "html5", "link", "img", "img_nodrag", "img_css", "img_cancel", "link_css"]:
        code, o = abx("open", f"{base}/links.html?el={el}")
        log.append(f"== {el}: abx open exit {code}: {o.splitlines()[-1] if o else ''}")
        ws = json.loads(direct.open(f"http://127.0.0.1:{CDP_PORT}/json/version").read())["webSocketDebuggerUrl"]
        tid = json.loads((scratch / "home" / "agents" / "spike.json").read_text())["targetId"]
        cdp = await CDP.connect(ws)
        sid = await cdp.attach(tid)

        async def send(method, params=None, timeout=4):
            t0 = time.monotonic()
            try:
                r = await cdp.send(method, params, session_id=sid, timeout=timeout)
                return r, round(time.monotonic() - t0, 3)
            except Exception as e:  # noqa: BLE001 (spike: log whatever happens)
                return f"{type(e).__name__}: {e}", round(time.monotonic() - t0, 3)

        await send("Emulation.setFocusEmulationEnabled", {"enabled": True})  # as abx's act does (ready_tab)
        r, _ = await send("Runtime.evaluate", {"expression": f"JSON.stringify(document.getElementById('{el}')"
                                                             f".getBoundingClientRect())", "returnByValue": True})
        box = json.loads(r["result"]["value"])
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        pre = []
        for i in range(12):
            pre.append((await send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x - 60 + 5 * i, "y": y + 20 - i,
                                                    "button": "none", "buttons": 0}))[1])
            await asyncio.sleep(0.012)
        steps = [("12 mouseMoved before, buttons=0: seconds each", pre)]
        steps.append(("mousePressed", *await send("Input.dispatchMouseEvent", {
            "type": "mousePressed", "x": x, "y": y, "button": "left", "buttons": 1, "clickCount": 1})))
        await asyncio.sleep(0.1)
        slow = []
        for i in range(1, 26):
            r, dt = await send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x + 6 * i, "y": y + (i % 3),
                                                            "button": "left", "buttons": 1})
            if dt > 0.5 or not isinstance(r, dict):
                slow.append((i, r, dt))
            await asyncio.sleep(0.012)
        steps.append(("25 mouseMoved, buttons=1: slow or failed", slow))
        await asyncio.sleep(0.1)
        steps.append(("mouseReleased", *await send("Input.dispatchMouseEvent", {
            "type": "mouseReleased", "x": x + 150, "y": y, "button": "left", "buttons": 0, "clickCount": 1})))
        await asyncio.sleep(1.5)
        after = []
        for i in range(3):
            r, dt = await send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x + 150 - 10 * i, "y": y + 40,
                                                            "button": "none", "buttons": 0})
            after.append((r, dt))
        steps.append(("3 mouseMoved after, buttons=0", after))
        page, _ = await send("Runtime.evaluate", {"expression": "JSON.stringify([location.href, window.DRAG, window.COUNT, (window.LOG || []).map(e => `${e.t}${e.n > 1 ? 'x' + e.n : ''}(${e.el},b${e.b ?? ''})`).join(' ')])",
                                                  "returnByValue": True})
        targets = (await cdp.send("Target.getTargets"))["targetInfos"]
        for s in steps:
            log.append(f"  {s}")
        log.append(f"  page: {page['result']['value'] if isinstance(page, dict) else page}")
        log.append(f"  page tabs: {[t['url'] for t in targets if t['type'] == 'page']}")
        await cdp.close()


def main():
    scratch.mkdir(parents=True)
    log = [f"front app: {subprocess.run(['lsappinfo', 'info', '-only', 'bundleid', subprocess.run(['lsappinfo', 'front'], capture_output=True, text=True).stdout.strip()], capture_output=True, text=True).stdout.strip()}"]
    srv = subprocess.Popen([sys.executable, str(root / "stealth-check" / "server.py"), str(www),
                            str(scratch / "probe.jsonl"), str(WEB_PORT)])
    try:
        time.sleep(0.5)
        asyncio.run(run(log))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
    print("\n".join(log))


main()
