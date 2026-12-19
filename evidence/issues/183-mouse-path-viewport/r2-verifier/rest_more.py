#!/usr/bin/env python3
"""#183 verifier r2: the fix wave's own paths (Run.act's `mouse_doc` / Tab.new_doc / human.approach_start), real abx
CLI, throwaway Chrome on 9335, stealth-check/www/topbar.html. Same harness as r1-verifier/verify.py (imported). Run
from the worktree root against main's or the branch's abx:

    uv run --project abx python evidence/issues/183-mouse-path-viewport/r2-verifier/rest_more.py ABX_PROJECT_DIR

A  new document under the resting pointer, then the same point again in that document: moves [>=10, 0] expected.
B  same-document navigation (`open` the same URL with a #fragment: timeOrigin stays) between two clicks at one point:
   the page saw the pointer rest, so [N, 0] expected.
C  corner: `click 2,2`, a new document, `click 2,2`: the approach must start inside the viewport, no document leave.
D  side channel (harness-only CDP session, main world listener): every mousemove the new document sees for a click at
   the resting point: position, movementX/Y; and consecutive mousemoves at an unchanged position.
"""
import asyncio
import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r1-verifier"))
import verify as v  # noqa: E402
from abx.cdp import CDP  # noqa: E402  (the harness's own client, from the worktree's abx; not the abx under test)

LISTEN = ("window.__mm=[];addEventListener('mousemove',e=>window.__mm.push([e.clientX,e.clientY,e.movementX,"
          "e.movementY,e.isTrusted]),true);'ok'")


async def page_eval(tag, expr):
    ver = json.load(urllib.request.urlopen("http://127.0.0.1:9335/json/version", timeout=5))
    cdp = await CDP.connect(ver["webSocketDebuggerUrl"])
    try:
        infos = (await cdp.send("Target.getTargets"))["targetInfos"]
        tid = next(t["targetId"] for t in infos if t["type"] == "page" and f"tag={tag}" in t["url"])
        sid = await cdp.attach(tid)
        r = await cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}, session_id=sid)
        return r["result"].get("value")
    finally:
        await cdp.close()


def show(tag, label):
    x = v.probe(tag)
    c = x.get("clicks", [])
    print(f"  [{tag}] {label}: moves before each mousedown={[k['moves'] for k in c]} firstMove={x.get('firstMove')} "
          f"mousemoves in document={x.get('mmEv')} mousedowns={[(k['el'], k['x'], k['y']) for k in c]} "
          f"document leaves={len(x.get('leaves', []))} {[(e['ty'], e['x'], e['y']) for e in x.get('leaves', [])][:6]}")
    return x


def summarize(mm, label):
    if not mm:
        print(f"  {label}: no mousemove seen")
        return
    dup = sum(a[:2] == b[:2] for a, b in zip(mm, mm[1:]))
    print(f"  {label}: {len(mm)} mousemoves, distinct positions={len({tuple(m[:2]) for m in mm})}, consecutive at an "
          f"unchanged position={dup}, all trusted={all(m[4] for m in mm)}")
    print(f"    first 3 (clientX, clientY, movementX, movementY)={[m[:4] for m in mm[:3]]} last={mm[-1][:4]}")
    print(f"    max |movement| in one event={max(max(abs(m[2]), abs(m[3])) for m in mm)}")


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 9335)) == 0:
            sys.exit("port 9335 in use")
    srv = subprocess.Popen([sys.executable, str(v.ROOT / "stealth-check/server.py"),
                            str(v.ROOT / "stealth-check/www"), str(v.LOG), str(v.WEB)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(v.BASE + "/topbar.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        print(f"abx project: {v.PROJECT}")
        print("\n== A: new document under the resting pointer, then the same point twice in it")
        v.abx("open", f"{v.BASE}/topbar.html?tag=a1")
        v.abx("click", "350,255")
        v.abx("open", f"{v.BASE}/topbar.html?tag=a2")
        v.abx("click", "350,255")
        v.abx("click", "350,255")
        show("a2", "expected [>=10, 0]")

        print("\n== B: same-document navigation (#fragment) between two clicks at one point")
        v.abx("open", f"{v.BASE}/topbar.html?tag=b1")
        v.abx("click", "350,255")
        v.abx("open", f"{v.BASE}/topbar.html?tag=b1#frag")
        v.abx("click", "350,255")
        show("b1", "expected [N, 0] (one document)")

        print("\n== C: corner 2,2, a new document, 2,2 again")
        v.abx("open", f"{v.BASE}/topbar.html?tag=c1")
        v.abx("click", "2,2")
        v.abx("open", f"{v.BASE}/topbar.html?tag=c2")
        v.abx("click", "2,2")
        show("c2", "expected >=10 moves, 0 leaves")

        print("\n== D: side channel on the moves a new document sees (and an ordinary path for comparison)")
        v.abx("open", f"{v.BASE}/topbar.html?tag=d1")
        print(f"  listener d1: {asyncio.run(page_eval('d1', LISTEN))}")
        v.abx("click", "350,255")
        summarize(asyncio.run(page_eval("d1", "window.__mm")), "d1 ordinary path (from the previous point)")
        v.abx("open", f"{v.BASE}/topbar.html?tag=d2")
        print(f"  listener d2: {asyncio.run(page_eval('d2', LISTEN))}")
        v.abx("click", "350,255")
        summarize(asyncio.run(page_eval("d2", "window.__mm")), "d2 click at the resting point on a new document")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={v.RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={v.RUN / 'profile'}"], capture_output=True)
        print(f"run dir: {v.RUN}")


if __name__ == "__main__":
    main()
