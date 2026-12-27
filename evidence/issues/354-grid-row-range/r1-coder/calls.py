"""Count the CDP calls one `abx snapshot` makes, and show its grid and table lines, on local pages in a throwaway
Chrome (#354).

usage: [PYTHONPATH=<a checkout's abx dir>] uv run --project abx python calls.py <www dir>
Headless Chrome on port 9342, profile in a fresh temp dir; static server on 127.0.0.1:8792. Never 9222/9333-9335.
Runs abx's own Run.cmd_snapshot on a Tab attached to the page and records each CDP method it sends. The page changes
between snapshots (a scroll of the grid, clicks, a removed attribute, an injected shadow-root grid) are main-world
scripts from this harness, not abx."""
import asyncio, functools, http.server, json, re, subprocess, sys, tempfile, threading, time, urllib.request
from collections import Counter

import abx
from abx import cli
from abx.cdp import CDP
from abx.page import Tab

PORT, WEB = 9342, 8792
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SCROLL = "document.getElementById('players').scrollTop = 1500"
CLICK = "document.querySelector('[data-key=points]').click()"
UNSET = "document.getElementById('players').removeAttribute('aria-rowcount')"
SHADOW = """(() => {
  const host = document.createElement('div');
  document.body.append(host);
  host.attachShadow({mode: 'open'}).innerHTML = '<div role=treegrid aria-label=Files aria-rowcount=-1>'
    + '<div role=row aria-rowindex=7><div role=gridcell>notes.txt</div></div>'
    + '<div role=row aria-rowindex=8><div role=gridcell>todo.txt</div></div></div>';
})()"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve(root):
    h = functools.partial(Quiet, directory=root)
    s = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


async def main(www):
    print("abx code:", abx.__file__)
    srv = serve(www)
    prof = tempfile.mkdtemp(prefix="abx-calls-")
    p = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}",
                          "--no-first-run", "--no-default-browser-check", "--window-size=1280,900", "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1))
                break
            except OSError:
                time.sleep(0.1)
        cdp = await CDP.connect(ws["webSocketDebuggerUrl"])
        print("browser:", ws.get("Browser"))
        target = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
        sid = await cdp.attach(target)
        sent, send = [], cdp.send

        async def counted(method, params=None, **kw):
            r = await send(method, params, **kw)
            sent.append((method, len(json.dumps(r))))
            return r

        async def load(page, *scripts):
            await send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/{page}"}, session_id=sid)
            await asyncio.sleep(1.5)
            for js in scripts:
                await send("Runtime.evaluate", {"expression": js}, session_id=sid)
                await asyncio.sleep(0.3)

        async def snapshot(label):
            run = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": tempfile.mkdtemp(prefix="abx-home-")})
            run.cdp, run.tab = cdp, Tab(cdp, target, sid)
            sent.clear()
            cdp.send = counted
            t0 = time.perf_counter()
            try:
                await run.cmd_snapshot()
            finally:
                cdp.send = send
            ms = (time.perf_counter() - t0) * 1000
            out = "\n".join(run.lines)
            calls = Counter(m for m, _ in sent)
            print(f"\n== {label}")
            print(f"CDP calls: {len(sent)} {dict(calls)}  ({ms:.0f} ms)")
            print("DOM.describeNode answer sizes (bytes):", [n for m, n in sent if m == "DOM.describeNode"])
            print("grid, treegrid and table lines:",
                  [ln for ln in out.splitlines() if re.match(r'\s*- (grid|treegrid|table) "', ln)] or "none")
            print("lines with a sort state:", [ln.strip() for ln in out.splitlines() if "sorted " in ln] or "none")
            print("page says:", (await send("Runtime.evaluate", {
                "expression": "document.getElementById('drawn')?.textContent ?? null", "returnByValue": True},
                session_id=sid))["result"].get("value"))
            print("first lines inside the grid:", [ln for ln in out.splitlines() if '"Rank"' in ln or '"1"' in ln][:2])

        await load("table.html")
        await snapshot("table.html, fresh load (grid draws rows 1-30 of 500)")
        await load("table.html", SCROLL)
        await snapshot("table.html, grid scrollTop set to 1500")
        await load("table.html", CLICK, CLICK, SCROLL)
        await snapshot("table.html, sorted by Points descending and grid scrolled to 1500")
        await load("table.html", UNSET)
        await snapshot("table.html, aria-rowcount removed from the grid")
        await load("table.html", SHADOW)
        await snapshot("table.html plus a treegrid in an open shadow root, aria-rowcount=-1, rows 7-8")
        await load("slider.html")
        await snapshot("slider.html (no grid, treegrid, table or header)")
        await cdp.close()
    finally:
        p.terminate()
        srv.shutdown()


asyncio.run(main(sys.argv[1]))
