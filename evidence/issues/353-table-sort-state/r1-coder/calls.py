"""Count the CDP calls one `abx snapshot` makes, and show its sort states, on local pages in a throwaway Chrome (#353).

usage: [PYTHONPATH=<a checkout's abx dir>] uv run --project abx python calls.py <www dir>
Headless Chrome on port 9342, profile in a fresh temp dir; static server on 127.0.0.1:8792. Never 9222/9333-9335.
Runs abx's own Run.cmd_snapshot on a Tab attached to the page and records each CDP method it sends. The page changes
between snapshots (clicks, an injected shadow-root table) are main-world scripts from this harness, not abx."""
import asyncio, functools, http.server, json, subprocess, sys, tempfile, threading, time, urllib.request
from collections import Counter

import abx
from abx import cli
from abx.cdp import CDP
from abx.page import Tab

PORT, WEB = 9342, 8792
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CLICK = "document.querySelector('[data-key=points]').click()"
UNSET = "document.querySelectorAll('[aria-sort]').forEach(e => e.removeAttribute('aria-sort'))"
SHADOW = """(() => {
  const host = document.createElement('div');
  document.body.append(host);
  host.attachShadow({mode: 'open'}).innerHTML = '<div role=table aria-label=Standings><div role=row>'
    + '<div role=columnheader aria-sort=ascending><button>Wins</button></div><div role=columnheader>Club</div></div>'
    + '<div role=row><div role=cell>3</div><div role=cell>Bears</div></div></div>';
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
                          "--no-first-run", "--no-default-browser-check", "about:blank"],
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
            try:
                await run.cmd_snapshot()
            finally:
                cdp.send = send
            out = "\n".join(run.lines)
            calls = Counter(m for m, _ in sent)
            print(f"\n== {label}")
            print(f"CDP calls: {len(sent)} {dict(calls)}")
            print(f"isolated-world calls (Page.createIsolatedWorld): {calls['Page.createIsolatedWorld']}")
            print("DOM.describeNode answer sizes (bytes):", [n for m, n in sent if m == "DOM.describeNode"])
            print("lines with a sort state:", [ln.strip() for ln in out.splitlines() if "(sorted" in ln
                                               or ", sorted" in ln] or "none")
            print("header lines:", [ln.strip() for ln in out.splitlines()
                                    if any(f'"{h}"' in ln for h in ("Team", "Games", "Goals", "Assists", "Points",
                                                                    "Wins", "Club", "Player"))][:9])

        await load("table.html")
        await snapshot("table.html, fresh load (aria-sort=none on Team..Points)")
        await load("table.html", CLICK)
        await snapshot("table.html after one click on Points")
        await load("table.html", CLICK, CLICK)
        await snapshot("table.html after two clicks on Points")
        await load("slider.html")
        await snapshot("slider.html (no column or row header)")
        await load("table.html", UNSET, SHADOW)
        await snapshot("table.html, light-DOM aria-sort removed, a table in an open shadow root sorted by Wins")
        await load("table.html", CLICK, CLICK, SHADOW)
        await snapshot("table.html after two clicks on Points, plus the shadow-root table sorted by Wins")
        await cdp.close()
    finally:
        p.terminate()
        srv.shutdown()


asyncio.run(main(sys.argv[1]))
