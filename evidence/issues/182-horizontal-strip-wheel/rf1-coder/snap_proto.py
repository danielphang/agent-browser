#!/usr/bin/env python3
"""#182 coder rf1 (V1 prototype): which sideways gesture moves a full-width scroll-snap strip one slide? Sends abx's own
`Tab.wheel(total, sideways=True)` (human.scroll_steps: 80-120 px steps 30-90 ms apart) with the pointer over the strip,
from a fresh page each trial, and reads the strip's scrollLeft once the snap has settled. Throwaway Chrome on 9335
(started by `abx open`), probe server on 8783.

    uv run --project abx python <this file> <label> [trials] [fast] [vertical]

With `fast`, a prototype cadence instead: 20-40 px steps 8-16 ms apart (not what abx sends). With `vertical`, container #v (600 px tall, y mandatory, full-height sections) wheeled
down with deltaY as main does."""
import asyncio
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from abx import chrome
from abx.cdp import CDP
from abx.page import Tab

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
LABEL = sys.argv[1]
TRIALS = int(sys.argv[2]) if len(sys.argv) > 2 else 10
FAST = "fast" in sys.argv[3:]
STRIPS = ("v",) if "vertical" in sys.argv[3:] else ("a", "b")
RUN = Path(tempfile.mkdtemp(prefix=f"abx-182p-{LABEL}-"))
WWW, LOG, WEB = RUN / "www", RUN / "probe.jsonl", 8783
BASE = f"http://127.0.0.1:{WEB}"
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0")


async def trial(tab, strip, frac):
    await tab.send("Page.navigate", {"url": BASE + "/snap-proto.html"})
    await asyncio.sleep(0.8)
    tab.ctx = None  # the isolated world died with the old document
    x, y, w, h = await tab.eval(f"(r => [r.x, r.y, r.width, r.height])(document.getElementById('{strip}').getBoundingClientRect())")
    await tab.move_to(x + w * tab.rng.uniform(0.2, 0.8), y + h / 2, w)
    if FAST:  # a trackpad-like burst: 20-40 px steps 8-16 ms apart (prototype only; abx does not send this)
        left = frac * w
        while left > 0:
            d = min(tab.rng.uniform(20, 40), left)
            await tab.mouse_event(type="mouseWheel", x=tab.mouse[0], y=tab.mouse[1], deltaX=d, deltaY=0)
            await asyncio.sleep(tab.rng.uniform(8, 16) / 1000)
            left -= d
    elif strip == "v":  # main's vertical wheel (Tab.wheel without sideways) over a y-mandatory snap container
        await tab.wheel(frac * h)
        await asyncio.sleep(0.8)
        return round(await tab.eval("document.getElementById('v').scrollTop")), h
    else:
        await tab.wheel(frac * w, sideways=True)
    await asyncio.sleep(0.8)
    return round(await tab.eval(f"document.getElementById('{strip}').scrollLeft")), w


async def main():
    ws = chrome.ensure(9335, str(RUN / "profile"))
    cdp = await CDP.connect(ws)
    tid = next(t["targetId"] for t in (await cdp.send("Target.getTargets"))["targetInfos"]
               if t["type"] == "page" and "snap-proto" in t["url"])
    tab = Tab(cdp, tid, await cdp.attach(tid), (400.0, 400.0))
    await tab.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
    await tab.send("Page.enable")
    for strip in STRIPS:
        for frac in (0.7, 1.0, 1.5):
            ends = [await trial(tab, strip, frac) for _ in range(TRIALS)]
            w = ends[0][1]
            moved = sum(e >= w for e, _ in ends)
            print(f"strip {strip} ({w:.0f} px), gesture {frac} x size = {frac * w:.0f} px: moved >= one slide "
                  f"{moved}/{TRIALS}; scrollLeft after = {[e for e, _ in ends]}", flush=True)
    await cdp.close()


if __name__ == "__main__":
    shutil.copytree(ROOT / "stealth-check/www", WWW)
    for f in (HERE / "pages").iterdir():
        shutil.copy(f, WWW)
    LOG.touch()
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        subprocess.run(["uv", "run", "--project", "abx", "abx", "open", BASE + "/snap-proto.html"], env=ENV,
                       capture_output=True, cwd=ROOT, timeout=120)
        asyncio.run(main())
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"run dir: {RUN}")
