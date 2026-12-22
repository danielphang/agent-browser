"""What `pressure` a page sees for a CDP mouse press and a move with the button held, with and without the `force`
parameter of Input.dispatchMouseEvent (for the pre-existing pressure tell this round proposes as an issue).

    uv run --project abx python force.py <worktree> <out.txt>

abx opens vdrag.html in a throwaway Chrome (CDP 9340, web 8780); then this script, over its own CDP session (test
code, not abx), adds a logger in the main world and sends press, move, release on "Card one" twice: once as abx does
(no `force`), once with force 0.5 on the press and the move. It prints each pointer event's type, pressure and buttons."""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
sys.path.insert(0, str(root / "abx"))
from abx.cdp import CDP  # noqa: E402

scratch = Path(tempfile.mkdtemp(prefix="v347-force-"))
env = dict(os.environ, ABX_PORT="9340", ABX_PROFILE=str(scratch / "profile"), ABX_HOME=str(scratch / "home"),
           ABX_PACE="0", ABX_AGENT="v347")
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


async def run(lines):
    ws = json.loads(DIRECT.open("http://127.0.0.1:9340/json/version").read())["webSocketDebuggerUrl"]
    tid = json.loads((scratch / "home" / "agents" / "v347.json").read_text())["targetId"]
    cdp = await CDP.connect(ws)
    sid = await cdp.attach(tid)

    async def ev(expr):
        return (await cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}, session_id=sid))[
            "result"].get("value")

    await ev("window.PL = []; for (const t of ['pointerdown','pointermove','pointerup']) addEventListener(t, e => "
             "{ if (t !== 'pointermove' || e.buttons) PL.push([t, e.pressure, e.buttons]); }, true); 1")
    box = json.loads(await ev("JSON.stringify(document.getElementById('src1').getBoundingClientRect())"))
    x, y = box["x"] + 30, box["y"] + 15
    for label, extra in (("as abx sends it (no force)", {}), ("with force 0.5 on press and move", {"force": 0.5})):
        await ev("PL.length = 0")
        m = lambda **p: cdp.send("Input.dispatchMouseEvent", p, session_id=sid)
        await m(type="mouseMoved", x=x, y=y, button="none", buttons=0)
        await m(type="mousePressed", x=x, y=y, button="left", buttons=1, clickCount=1, **extra)
        await asyncio.sleep(0.05)
        await m(type="mouseMoved", x=x + 10, y=y + 2, button="left", buttons=1, **extra)
        await asyncio.sleep(0.05)
        await m(type="mouseReleased", x=x + 10, y=y + 2, button="left", buttons=0, clickCount=1)
        await asyncio.sleep(0.2)
        lines.append(f"{label}: {await ev('JSON.stringify(PL)')}")
    await cdp.close()


def main():
    www = scratch / "www"
    shutil.copytree(Path(__file__).parent / "www", www)
    srv = subprocess.Popen([sys.executable, str(root / "stealth-check" / "server.py"), str(www),
                            str(scratch / "probe.jsonl"), "8780"])
    lines = []
    try:
        time.sleep(0.7)
        p = subprocess.run(["uv", "run", "--project", str(root / "abx"), "abx", "open",
                            "http://127.0.0.1:8780/vdrag.html"], env=env, capture_output=True, text=True)
        lines.append(f"abx open exit {p.returncode}: {p.stdout.strip().splitlines()[-1:]}")
        asyncio.run(run(lines))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


main()
