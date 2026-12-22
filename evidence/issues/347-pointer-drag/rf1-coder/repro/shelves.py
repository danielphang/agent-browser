"""#347 rf1: drag.html's Shelves section on a throwaway Chrome, with the worktree's abx (or another abx project).

    uv run --project abx python shelves.py <abx project dir> <worktree> <label> <runs>

Ports: CDP 9341, web 8781. Each run: `abx open` a fresh load, `abx snapshot`, `drag <Box> --to <Shelf B>`, `snapshot`,
`drag <Box> --to <Tray>`, `snapshot`. Before the drags it reads, over its own CDP session (test code, not abx), the
rects of Shelf B's text, the shelves box's client area, the Tray's text and the Sale banner, and after them the page's
`Dropped on:` line and every pointerdown/pointerup the probe logged. One JSON line per run to stdout."""
import asyncio
from contextlib import suppress
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

proj, root, label, runs = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3], int(sys.argv[4])
sys.path.insert(0, str(proj))
from abx.cdp import CDP  # noqa: E402

CDP_PORT, WEB_PORT = 9341, 8781
scratch = Path(tempfile.mkdtemp(prefix=f"s347-{label}-"))
env = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(scratch / "profile"), ABX_HOME=str(scratch / "home"),
           ABX_PACE="0", ABX_AGENT="s347")
REF = re.compile(r'^\s*- (\S+) "(.*?)".*?\[((?:f\d+)?e\d+)\]')
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
GEOM = """JSON.stringify((() => {
  const text = id => { const r = document.createRange(); r.selectNodeContents(document.getElementById(id).firstChild);
                       const b = r.getBoundingClientRect(); return [b.x, b.y, b.width, b.height]; };
  const box = id => { const e = document.getElementById(id), b = e.getBoundingClientRect();
                      return [b.x + e.clientLeft, b.y + e.clientTop, e.clientWidth, e.clientHeight]; };
  return {shelfB_text: text('shelf-b'), shelves_client: box('shelves'), tray_text: text('tray'), sale: box('sale'),
          dropped: document.getElementById('dropped').textContent};
})())"""


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(proj), "abx", *a], env=env, capture_output=True, text=True,
                       timeout=120)
    return {"argv": ["abx", *a], "exit": p.returncode, "out": p.stdout.strip(), "err": p.stderr.strip()[-400:],
            "t0": t0, "t1": time.time()}


def find(snap, role, name):
    return next((m[3] for line in snap.splitlines() if (m := REF.match(line)) and m[1] == role and m[2] == name), "e0")


async def page(expr):
    ws = json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/version").read())["webSocketDebuggerUrl"]
    tid = json.loads((scratch / "home" / "agents" / "s347.json").read_text())["targetId"]
    cdp = await CDP.connect(ws)
    try:
        sid = await cdp.attach(tid)
        r = await cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}, session_id=sid)
        return json.loads(r["result"]["value"])
    finally:
        await cdp.close()


def main():
    log = scratch / "probe.jsonl"
    srv = subprocess.Popen([sys.executable, str(root / "stealth-check" / "server.py"), str(root / "stealth-check" / "www"),
                            str(log), str(WEB_PORT)])
    try:
        time.sleep(0.7)
        for i in range(runs):
            tag = f"s{label}{i}"
            o = abx("open", f"http://127.0.0.1:{WEB_PORT}/drag.html?tag={tag}")
            s = abx("snapshot")
            before = asyncio.run(page(GEOM))
            box, shelf, tray = (find(s["out"], "StaticText", n) for n in ("Box", "Shelf B", "Tray"))
            d1 = abx("drag", box, "--to", shelf)
            a = asyncio.run(page(GEOM))["dropped"]
            d2 = abx("drag", box, "--to", tray)
            b = asyncio.run(page(GEOM))["dropped"]
            time.sleep(1.2)
            held = []
            for line in log.read_text().splitlines():
                with suppress(ValueError):
                    rec = json.loads(line)
                    if rec.get("tag") == tag and rec.get("page", "").endswith("drag.html"):
                        held = (rec.get("x") or {}).get("held", [])
            def during(d):
                return [(h["ty"], round(h["x"]), round(h["y"])) for h in held
                        if h["ty"] != "move" and d["t0"] * 1000 <= h["wall"] <= d["t1"] * 1000 + 300]
            print(json.dumps({"label": label, "run": i, "open": o["exit"], "geom": before,
                              "shelf": [d1["exit"], d1["out"] or d1["err"]], "dropped_after_shelf": a,
                              "shelf_events": during(d1), "tray": [d2["exit"], d2["out"] or d2["err"]],
                              "dropped_after_tray": b, "tray_events": during(d2)}), flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)


main()
