"""#146 reproduction: real `abx` (from the given project dir) against stealth-check/www/selfclose*.html on a throwaway
Chrome :9335, plus a raw-CDP spike on what Chrome sends for a tab that closed itself.
usage: uv run --project abx python repro.py <abx-project-dir> <www-dir> <out-dir>"""
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from websockets.asyncio.client import connect

ABX, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
PORT, WEB = 9335, 8772
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.mkdtemp(prefix="r146-"))
T = (OUT / "transcript.txt").open("w")
res = {}


def env(agent):
    return dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"),
                ABX_PACE="0", ABX_AGENT=agent)


def abx(agent, *a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=env(agent), capture_output=True, text=True,
                       timeout=180)
    dt = time.time() - t0
    T.write(f"$ ABX_AGENT={agent} abx {' '.join(a)}\n[exit {p.returncode}] [{dt:.2f}s]\n--- stdout\n{p.stdout}"
            f"--- stderr\n{p.stderr}\n")
    T.flush()
    return p.returncode, p.stdout, dt


def pages():
    ls = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())
    ps = [(t["id"], t["url"]) for t in ls if t["type"] == "page"]
    T.write(f"# /json/list pages: {ps}\n")
    T.flush()
    return ps


def note(s):
    T.write(f"# {s}\n")
    T.flush()
    print(s, flush=True)


def ref(out, role, name):
    for ln in out.splitlines():
        m = re.match(r'^\s*- (\S+) "(.*?)".*\[(e\d+)\]', ln)
        if m and m.group(1) == role and m.group(2) == name:
            return m.group(3)
    return "e0"


async def spike(popup_id):
    """Attach to the popup like abx does, close it from its own page, then send on its session: log every message."""
    ws_url = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=5).read())[
        "webSocketDebuggerUrl"]
    msgs = []
    async with connect(ws_url, max_size=None) as ws:
        async def call(mid, method, params=None, sid=None):
            m = {"id": mid, "method": method, "params": params or {}}
            if sid:
                m["sessionId"] = sid
            await ws.send(json.dumps(m))
            while True:
                r = json.loads(await asyncio.wait_for(ws.recv(), 5))
                msgs.append(r)
                if r.get("id") == mid:
                    return r
        sid = (await call(1, "Target.attachToTarget", {"targetId": popup_id, "flatten": True}))["result"]["sessionId"]
        await call(2, "Runtime.evaluate", {"expression": "setTimeout(() => window.close(), 50); 1"}, sid)
        await asyncio.sleep(1.0)
        await call(3, "Runtime.evaluate", {"expression": "1"}, sid)
        await call(4, "Page.createIsolatedWorld", {"frameId": popup_id, "worldName": "x"}, sid)
        await call(5, "Target.getTargets")
    return msgs


srv = subprocess.Popen([sys.executable, str(ABX.parent / "stealth-check" / "server.py"), str(WWW),
                        str(RUN / "probe.jsonl"), str(WEB)])
try:
    time.sleep(1)
    # S1: the popup closes itself on the click (window.close() in the click handler)
    a = "s1"
    abx(a, "open", f"{BASE}/selfclose.html")
    _, s, _ = abx(a, "snapshot")
    abx(a, "type", ref(s, "textbox", "Notes"), "aisle please")
    _, s, _ = abx(a, "snapshot")
    c, o, _ = abx(a, "click", ref(s, "button", "Choose seat"))
    _, s, _ = abx(a, "snapshot")
    before = pages()
    c1, o1, d1 = abx(a, "click", ref(s, "button", "Seat 12A"))
    after_click = pages()
    c2, o2, d2 = abx(a, "snapshot")
    after_snap = pages()
    c3, o3, _ = abx(a, "back")
    res["S1"] = {"click_exit": c1, "click_s": round(d1, 2), "click_out": o1, "pages_before": before,
                 "pages_after_click": after_click, "snapshot_exit": c2, "snapshot_head": o2.splitlines()[:3],
                 "snapshot_has_pick": "picked: 12A" in o2, "snapshot_has_notes": "aisle please" in o2,
                 "pages_after_snapshot": after_snap, "back_exit": c3, "back_out": o3}
    note(f"S1 click exit={c1} {d1:.1f}s out={o1!r}")
    note(f"S1 next snapshot exit={c2} head={o2.splitlines()[:3]!r} picked={'picked: 12A' in o2} "
         f"notes={'aisle please' in o2}")
    note(f"S1 back exit={c3} out={o3!r}")
    # S2: the popup closes itself 4 s after the click (after the click's command returned)
    a = "s2"
    abx(a, "open", f"{BASE}/selfclose.html")
    _, s, _ = abx(a, "snapshot")
    abx(a, "click", ref(s, "button", "Choose seat"))
    _, s, _ = abx(a, "snapshot")
    c1, o1, d1 = abx(a, "click", ref(s, "button", "Seat 14C"))
    time.sleep(6)
    before = pages()
    c2, o2, d2 = abx(a, "text")
    after = pages()
    res["S2"] = {"click_exit": c1, "click_s": round(d1, 2), "click_out": o1, "pages_before_text": before,
                 "text_exit": c2, "text_s": round(d2, 2), "text_out": o2, "pages_after_text": after}
    note(f"S2 click exit={c1} {d1:.1f}s out={o1!r}")
    note(f"S2 text 6 s later exit={c2} {d2:.1f}s out={o2!r} pages before={len(before)} after={len(after)}")
    # spike: raw messages for a closed tab's session
    a = "sp"
    abx(a, "open", f"{BASE}/selfclose.html")
    _, s, _ = abx(a, "snapshot")
    abx(a, "click", ref(s, "button", "Choose seat"))
    popup = next(i for i, u in pages() if u.endswith("/selfclose-popup.html"))
    res["spike"] = asyncio.run(spike(popup))
    note("spike messages:\n" + "\n".join(json.dumps(m) for m in res["spike"]))
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", str(RUN / "profile")])
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
