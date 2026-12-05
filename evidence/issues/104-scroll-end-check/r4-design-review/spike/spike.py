"""#104 design review (loop 4): run design.md's own SCROLL_JS sketch (section 2.1, verbatim) and its stop rule
(section 2.2) against pages that test the S2 premise, beside main's behaviour (one wheel run of the full amount).

Throwaway HEADLESS Chrome on its own port (9353) and profile ($SCRATCH), local pages only. Run from the worktree root:
  SCRATCH=<scratch dir> uv run --project abx python evidence/issues/104-scroll-end-check/r4-design-review/spike/spike.py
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
HERE = WT / "evidence/issues/104-scroll-end-check/r4-design-review/spike"
SCRATCH = Path(os.environ["SCRATCH"])
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PORT = 9353
SERVE = {8821: WT / "stealth-check/www", 8822: HERE / "pages"}

SCROLL_JS = r"""function (down) {
  const hit = this.nodeType === 1 ? this : this.parentElement || this.getRootNode().host;
  const last = globalThis.abxScroll, root = document.scrollingElement;
  globalThis.abxScroll = null;
  const path = [];
  for (let e = hit; e && e.nodeType !== 9;) {
    if (e.nodeType === 1) path.push(e);
    const next = e.assignedSlot || e.parentNode;
    e = next && next.nodeType === 11 ? next.host : next;
  }
  for (const e of [document.body, root]) if (e && !path.includes(e)) path.push(e);
  if (/^(iframe|frame|embed|object|canvas)$/.test(hit.localName)
      || path.some(e => getComputedStyle(e).position === 'sticky')) return null;
  const r = hit.getBoundingClientRect();
  globalThis.abxScroll = {hit, x: r.left, y: r.top, tops: path.map(e => [e, e.scrollTop])};
  if (!last) return null;
  const tops = last.tops.filter(([e]) => e.isConnected).reduce((s, [e, t]) => s + e.scrollTop - t, 0);
  const was = last.hit.isConnected && last.hit.getBoundingClientRect();
  const shifted = !was || Math.abs(was.left - last.x) >= 1 || Math.abs(was.top - last.y) >= 1;
  const moved = Math.abs(tops) < 1 && was && shifted ? null : tops;
  const atEnd = e => !(e === root || e === document.body || /auto|scroll|overlay/.test(getComputedStyle(e).overflowY))
    || e.scrollHeight <= e.clientHeight
    || (down ? e.scrollTop + e.clientHeight >= e.scrollHeight - 1 : e.scrollTop < 1);
  return [moved, moved !== null && Math.abs(moved) < 1 && last.hit === hit && !shifted && path.every(atEnd)];
}"""
PATH_JS = r"""function () {
  const hit = this.nodeType === 1 ? this : this.parentElement || this.getRootNode().host;
  const path = [];
  for (let e = hit; e && e.nodeType !== 9;) {
    if (e.nodeType === 1) path.push(e.localName + (e.id ? '#' + e.id : ''));
    const next = e.assignedSlot || e.parentNode;
    e = next && next.nodeType === 11 ? next.host : next;
  }
  return path;
}"""


def log(f, obj):
    line = obj if isinstance(obj, str) else json.dumps(obj)
    print(line)
    f.write(line + "\n")
    f.flush()


async def scroll_read(tab, down):
    """design.md 2.1 Tab._scroll_read: getLayoutMetrics, getNodeForLocation, then Tab.call (resolveNode + callFunctionOn)."""
    px, py = (await tab.viewport())[2:]
    r = await tab.send("DOM.getNodeForLocation", {"x": int(tab.mouse[0] + px), "y": int(tab.mouse[1] + py),
                                                  "includeUserAgentShadowDOM": False, "ignorePointerEventsNone": False})
    if r.get("frameId", tab.target_id) != tab.target_id:
        return None, None
    try:
        return await tab.call(r["backendNodeId"], SCROLL_JS, {"value": down}), r["backendNodeId"]
    except CDPError:
        return None, r["backendNodeId"]


async def design_scroll(tab, f, total_px):
    """design.md 2.2: a screenful at a time, one read after each, stop after two reads in a row whose end is true."""
    screen = (await tab.viewport())[1]
    down = total_px > 0
    await scroll_read(tab, down)
    moved, ends, left, n = 0.0, 0, abs(total_px), 0
    while left > 0 and ends < 2:
        batch = min(screen, left)
        left -= batch
        await tab.wheel(batch if down else -batch)
        r, hit = await scroll_read(tab, down)
        n += 1
        if r is None:
            moved, ends = None, 0
        else:
            m, end = r
            moved = None if moved is None or m is None else moved + m
            ends = ends + 1 if end else 0
        log(f, f"   read {n}: hit={hit} read={json.dumps(r)} ends={ends} | {await tab.eval('document.title')}")
    await asyncio.sleep(0.3)
    r, _ = await scroll_read(tab, down)
    moved = None if moved is None or r is None or r[0] is None else moved + r[0]
    return moved, ends >= 2


def scrolled_line(moved, at_end, px):
    """design.md 2.2 cli.scrolled_line."""
    end = (" (at bottom)" if px > 0 else " (at top)") if at_end else ""
    if moved is None:
        return "scrolled: ?" + end if at_end else "scrolled: ? (could not measure the scroll under the pointer)"
    return f"scrolled: {abs(moved):.0f}px" + end


async def open_page(tab, url, pointer):
    await tab.send("Page.navigate", {"url": url})
    await asyncio.sleep(1.5)
    tab.ctx, tab.mouse = None, pointer


async def run(tab, f, url, pointer, px=20000):
    log(f, f"## {url} pointer={pointer}")
    await open_page(tab, url, pointer)
    px0, py0 = (await tab.viewport())[2:]
    r = await tab.send("DOM.getNodeForLocation", {"x": int(pointer[0] + px0), "y": int(pointer[1] + py0),
                                                  "includeUserAgentShadowDOM": False, "ignorePointerEventsNone": False})
    log(f, f"   walked path from the CDP hit: {await tab.call(r['backendNodeId'], PATH_JS)}")
    log(f, f"   before: {await tab.eval('document.title')}")
    t0 = time.monotonic()
    moved, at_end = await design_scroll(tab, f, px)
    log(f, f"   DESIGN [{time.monotonic() - t0:.1f}s] {scrolled_line(moved, at_end, px)} | {await tab.eval('document.title')}")
    await open_page(tab, url, pointer)
    t0 = time.monotonic()
    await tab.wheel(px)
    await asyncio.sleep(0.3)
    log(f, f"   MAIN   [{time.monotonic() - t0:.1f}s] (no line) | {await tab.eval('document.title')}")


async def main():
    out = HERE / "spike-output.txt"
    servers = [subprocess.Popen([sys.executable, "-m", "http.server", "--bind", "127.0.0.1", str(p), "--directory",
                                 str(d)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for p, d in SERVE.items()]
    chrome = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}",
                               "--remote-debugging-address=127.0.0.1", f"--user-data-dir={SCRATCH / 'review-profile'}",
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
        with out.open("w") as f:
            log(f, f"# {version} headless=new, viewport {(await tab.viewport())[:2]}, SCROLL_JS = design.md 2.1 sketch")
            pages = [
                ("http://127.0.0.1:8821/longlist.html", (600, 400)),
                ("http://127.0.0.1:8821/shadowscroll.html?mode=closed-slot", (600, 400)),
                ("http://127.0.0.1:8822/closed-sticky-slot.html", (600, 400)),
                ("http://127.0.0.1:8822/closed-sticky-slot.html", (600, 600)),
                ("http://127.0.0.1:8822/body-100.html", (600, 400)),
                ("http://127.0.0.1:8822/closed-slot-rerender.html", (600, 400)),
            ]
            for url, pointer in pages:
                try:
                    await run(tab, f, url, pointer)
                except CDPError as e:
                    log(f, f"   CDPError: {e}")
        await cdp.close()
    finally:
        chrome.terminate()
        for s in servers:
            s.terminate()


asyncio.run(main())
