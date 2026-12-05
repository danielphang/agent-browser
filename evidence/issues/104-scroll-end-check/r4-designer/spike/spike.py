"""#104 design spike (designer, loop 4): ground the CDP facts design.md relies on, in a throwaway HEADLESS Chrome
(own port 9347, own profile in $SCRATCH, no window, local pages only), and run the proposed stop rule as a prototype.

Run from the worktree root:
  SCRATCH=<scratch dir> uv run --project abx python evidence/issues/104-scroll-end-check/r4-designer/spike/spike.py

For each page: hit-test the pointer with DOM.getNodeForLocation (page coordinates, as Tab.cover does), resolve the hit
into the abx isolated world (Tab.call), walk its ancestors (assignedSlot, parentNode, ShadowRoot.host) and read each
one's scroll state; then wheel one screenful (Tab.wheel, the human step shape) and read again from the SAME node.
The prototype rule: a screenful is "still" when the hit is measurable (this frame; not iframe/frame/embed/object/canvas),
no sticky element is on its path, the walked offsets moved < 1 px, every scroll container on the path plus the root is at
its end in the wheel's direction (the root and <body> count whatever their overflow-y, so an html/body scroll lock that
cuts content off is never "at its end"), and the hit is the same node and did not move on screen. Two still screenfuls
stop.
"""
import asyncio
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from abx.cdp import CDP, CDPError
from abx.page import Tab

WT = Path("/Users/dphang/dev/agent-browser-wt/issue-104")
EV = WT / "evidence/issues/104-scroll-end-check"
SCRATCH = Path(os.environ["SCRATCH"])
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 9347
SERVE = {8797: WT / "stealth-check/www", 8798: EV / "r4-designer/spike/pages", 8799: EV / "r3-verifier/repro/pages",
         8800: EV / "rf2-coder/repro/cost/pages"}
UNMEASURABLE = {"IFRAME", "FRAME", "EMBED", "OBJECT", "CANVAS"}

WALK_JS = """function () {
  const chain = [];
  for (let e = this; e && e.nodeType !== 9;) {
    if (e.nodeType === 1) chain.push(e);
    const next = e.assignedSlot || e.parentNode;
    e = next && next.nodeType === 11 ? next.host : next;
  }
  const root = document.scrollingElement;
  if (!chain.includes(root)) chain.push(root);
  const r = this.getBoundingClientRect();
  return {hit: this.localName, assignedSlot: this.assignedSlot ? this.assignedSlot.localName : null,
          rect: [r.left, r.top], title: document.title,
          chain: chain.map(e => { const s = getComputedStyle(e);
            return {name: e.localName + (e.id ? '#' + e.id : ''), root: e === root || e === document.body, oy: s.overflowY, pos: s.position,
                    top: e.scrollTop, sh: e.scrollHeight, ch: e.clientHeight}; })};
}"""
EFP_JS = "(([x, y]) => { const e = document.elementFromPoint(x, y); return e && e.localName + (e.id ? '#' + e.id : ''); })"


def log(f, obj):
    line = obj if isinstance(obj, str) else json.dumps(obj)
    print(line)
    f.write(line + "\n")
    f.flush()


async def hit(tab):
    px, py = (await tab.viewport())[2:]
    r = await tab.send("DOM.getNodeForLocation", {"x": int(tab.mouse[0] + px), "y": int(tab.mouse[1] + py),
                                                  "includeUserAgentShadowDOM": False, "ignorePointerEventsNone": False})
    d = (await tab.send("DOM.describeNode", {"backendNodeId": r["backendNodeId"]}))["node"]
    return r["backendNodeId"], r.get("frameId"), d["nodeName"], d.get("assignedSlot")


def at_end(c, down):
    scroller = c["root"] or (c["oy"] in ("auto", "scroll", "overlay") and c["sh"] > c["ch"])
    return not scroller or (c["top"] + c["ch"] >= c["sh"] - 1 if down else c["top"] < 1)


async def batch(tab, main_frame, down, screen):
    """One screenful with the prototype measurement around it."""
    b0, f0, n0, slot0 = await hit(tab)
    a = await tab.call(b0, WALK_JS) if n0 not in UNMEASURABLE else None
    await tab.wheel(screen if down else -screen)
    await asyncio.sleep(0.3)
    b1, f1, n1, _ = await hit(tab)
    measurable = f0 == main_frame and f1 == main_frame and n0 not in UNMEASURABLE and n1 not in UNMEASURABLE
    row = {"hit0": [b0, n0], "hit1": [b1, n1], "frame_ok": f0 == main_frame and f1 == main_frame,
           "cdp_assignedSlot": slot0, "measurable": measurable}
    if a is not None:
        b = await tab.call(b0, WALK_JS)
        d_off = sum(y["top"] - x["top"] for x, y in zip(a["chain"], b["chain"]))
        d_hit = [b["rect"][0] - a["rect"][0], b["rect"][1] - a["rect"][1]]
        s1 = all(at_end(c, down) for c in b["chain"])
        sticky = any(c["pos"] == "sticky" for c in b["chain"])
        still = measurable and not sticky and abs(d_off) < 1 and s1 and b1 == b0 and max(map(abs, d_hit)) < 1
        moved = -d_hit[1] if abs(d_hit[1]) > abs(d_off) else d_off
        row.update({"js_assignedSlot": a["assignedSlot"], "path": [c["name"] for c in a["chain"]],
                    "d_offsets": round(d_off, 1), "d_hit_xy": [round(v, 1) for v in d_hit], "moved": round(moved, 1),
                    "S1_chain_at_end": s1, "S2_same_and_static": b1 == b0 and max(map(abs, d_hit)) < 1,
                    "sticky_on_path": sticky, "still": still, "title": b["title"],
                    "scrollers": [[c["name"], c["oy"], round(c["top"]), c["sh"] - c["ch"]] for c in b["chain"]
                                  if c["root"] or c["oy"] in ("auto", "scroll", "overlay")]})
    else:
        row.update({"still": False, "title": await tab.eval("document.title")})
    return row


async def run_page(tab, f, main_frame, url, pointer, pre=None, down=True, max_batches=20):
    await tab.send("Page.navigate", {"url": url})
    await asyncio.sleep(1.5)
    tab.ctx = None
    log(f, f"## {url} pointer={pointer}")
    if pre:
        tab.mouse = pre[0]
        await tab.wheel(pre[1])
        await asyncio.sleep(0.5)
        log(f, f"   pre-scroll {pre[1]} px at {pre[0]}: title={await tab.eval('document.title')}")
    tab.mouse = pointer
    log(f, f"   isolated-world elementFromPoint: {await tab.eval(f'({EFP_JS})({list(pointer)})')}")
    screen = (await tab.viewport())[1]
    still, t0 = 0, time.monotonic()
    for i in range(max_batches):
        row = await batch(tab, main_frame, down, screen)
        still = still + 1 if row["still"] else 0
        log(f, {"batch": i + 1, **row})
        if still >= 2:
            log(f, f"   STOP after {i + 1} screenfuls ({time.monotonic() - t0:.1f}s): title={row['title']}")
            return
    log(f, f"   NO EARLY STOP: {max_batches} screenfuls ({time.monotonic() - t0:.1f}s): "
           f"title={await tab.eval('document.title')}")


async def latch(tab, f, pause):
    """nested.html: one continuous wheel run over the inner list, then a pause, then one more screenful."""
    await tab.send("Page.navigate", {"url": "http://127.0.0.1:8798/nested.html"})
    await asyncio.sleep(1.5)
    tab.ctx, tab.mouse = None, (600, 400)
    await tab.wheel(3000)
    await asyncio.sleep(0.3)
    t1 = await tab.eval("document.title")
    await asyncio.sleep(pause)
    await tab.wheel(800)
    await asyncio.sleep(0.3)
    log(f, f"## latch nested.html: after continuous 3000 px: {t1}; after a {pause}s pause + 800 px: "
           f"{await tab.eval('document.title')}")


async def main():
    out = EV / "r4-designer/spike/spike-output.txt"
    servers = [subprocess.Popen([sys.executable, "-m", "http.server", "--bind", "127.0.0.1", str(p), "--directory",
                                 str(d)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for p, d in SERVE.items()]
    chrome = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}",
                               "--remote-debugging-address=127.0.0.1", f"--user-data-dir={SCRATCH / 'spike-profile'}",
                               "--no-first-run", "--no-default-browser-check", "--window-size=1200,800", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(75):
            time.sleep(0.2)
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1) as r:
                    ws, version = (v := json.load(r))["webSocketDebuggerUrl"], v["Browser"]
                break
            except OSError:
                pass
        cdp = await CDP.connect(ws)
        tid = next(t["targetId"] for t in (await cdp.send("Target.getTargets"))["targetInfos"] if t["type"] == "page")
        tab = Tab(cdp, tid, await cdp.attach(tid), mouse=(600, 400))
        main_frame = (await tab.send("Page.getFrameTree"))["frameTree"]["frame"]["id"]
        with out.open("w") as f:
            log(f, f"# {version} headless=new, viewport {(await tab.viewport())[:2]}, abx from {WT / 'abx'}")
            pages = [
                ("http://127.0.0.1:8797/shadowscroll.html?mode=slot", (600, 400), None),
                ("http://127.0.0.1:8797/shadowscroll.html?mode=closed", (600, 400), None),
                ("http://127.0.0.1:8797/shadowscroll.html?mode=closed-slot", (600, 400), None),
                ("http://127.0.0.1:8797/shadowscroll2.html?mode=longdoc", (600, 400), None),
                ("http://127.0.0.1:8797/shadowscroll2.html?mode=div", (600, 400), None),
                ("http://127.0.0.1:8797/shadowscroll2.html?mode=ce", (600, 400), None),
                ("http://127.0.0.1:8799/v-lightbox.html", (600, 400), None),
                ("http://127.0.0.1:8799/v-r3-docend-div-closed-half.html", (600, 600), ((600, 200), 4000)),
                ("http://127.0.0.1:8799/v-r3-docend-div-closed-half.html", (600, 200), ((600, 200), 4000)),
                ("http://127.0.0.1:8799/v-r3-docend-ce-closed.html", (600, 400), ((600, 400), 3000)),
                ("http://127.0.0.1:8800/v-rf2-short.html", (600, 400), None),
                ("http://127.0.0.1:8797/longlist.html", (600, 400), None),
                ("http://127.0.0.1:8798/nested.html", (600, 400), None),
                ("http://127.0.0.1:8798/closed-slot-sticky.html", (300, 400), None),
                ("http://127.0.0.1:8798/closed-slot-sticky.html", (900, 400), None),
                ("http://127.0.0.1:8798/transform.html", (600, 400), None),
                ("http://127.0.0.1:8798/canvas.html", (600, 400), None),
                ("http://127.0.0.1:8798/locked-body.html", (600, 400), None),
                ("http://127.0.0.1:8798/locked-root.html", (600, 400), None),
                ("http://127.0.0.1:8798/fixed.html", (600, 400), None),
            ]
            for url, pointer, pre in pages:
                try:
                    await run_page(tab, f, main_frame, url, pointer, pre)
                except CDPError as e:
                    log(f, f"   CDPError: {e}")
            for pause in (0.1, 0.7):
                await latch(tab, f, pause)
        await cdp.close()
    finally:
        chrome.terminate()
        for s in servers:
            s.terminate()


asyncio.run(main())
