"""Capture what Chrome reports for the Players grid on stealth-check/www/table.html (#354).

usage: uv run --project abx python capture.py <www dir> <out dir>
Headless Chrome on port 9341, profile in a fresh temp dir; static server on 127.0.0.1:8791. Never 9222/9333-9335.
Writes Accessibility.getFullAXTree on load (ax-grid.json) and after the grid's scrollTop is set to 1500
(ax-grid-scrolled.json), DOM.describeNode of the grid element (depth -1, pierce) on load (grid-dom.json), and prints
the grid's and one row's AX nodes and every AX property name on grid, row and gridcell nodes, to show whether the AX
tree carries aria-rowcount or aria-rowindex. The reads here are main-world Runtime.evaluate calls: this script
builds a test fixture and is not abx."""
import asyncio, json, subprocess, sys, tempfile, threading, time, urllib.request, functools, http.server
from pathlib import Path
from abx.cdp import CDP

PORT, WEB = 9341, 8791
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def serve(root):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    h.log_message = lambda *a: None
    s = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def role(x):
    return x.get("role", {}).get("value")


async def main(www, out):
    out = Path(out)
    srv = serve(www)
    prof = tempfile.mkdtemp(prefix="abx-cap-")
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
        t = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
        sid = await cdp.attach(t)
        await cdp.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/table.html"}, session_id=sid)
        await asyncio.sleep(1.5)

        async def page(expr, by_value=True):
            return (await cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": by_value},
                                   session_id=sid))["result"]

        nodes = (await cdp.send("Accessibility.getFullAXTree", {}, session_id=sid))["nodes"]
        (out / "ax-grid.json").write_text(json.dumps(nodes, indent=1))
        grid = next(x for x in nodes if role(x) == "grid")
        print("grid AX node:", json.dumps(grid, indent=1))
        row = next(x for x in nodes if role(x) == "row" and x.get("parentId") != grid["nodeId"])
        print("a player row's AX node:", json.dumps(row, indent=1))
        for r in ("grid", "row", "gridcell", "table", "columnheader"):
            print(f"AX property names on every {r}:",
                  sorted({p["name"] for x in nodes if role(x) == r for p in x.get("properties", [])}))
        raw = json.dumps(nodes)
        print("'rowcount' in the AX tree:", "rowcount" in raw.lower(), "| 'rowindex' in the AX tree:",
              "rowindex" in raw.lower())
        print("page:", await page("[document.getElementById('drawn').textContent, "
                                  "document.getElementById('players').getAttribute('aria-rowcount'), "
                                  "[...document.querySelectorAll('#players [aria-rowindex]')]"
                                  ".map(r => r.getAttribute('aria-rowindex')).join(',')]"))
        el = await page("document.getElementById('players')", by_value=False)
        dom = await cdp.send("DOM.describeNode", {"objectId": el["objectId"], "depth": -1, "pierce": True},
                             session_id=sid)
        (out / "grid-dom.json").write_text(json.dumps(dom["node"], indent=1))
        print("grid backendNodeId: AX", grid["backendDOMNodeId"], "describe", dom["node"]["backendNodeId"],
              "| describe answer bytes:", len(json.dumps(dom)))

        await page("document.getElementById('players').scrollTop = 1500")
        await asyncio.sleep(0.5)
        nodes = (await cdp.send("Accessibility.getFullAXTree", {}, session_id=sid))["nodes"]
        (out / "ax-grid-scrolled.json").write_text(json.dumps(nodes, indent=1))
        print("after scrollTop = 1500, page:", await page(
            "[document.getElementById('players').scrollTop, document.getElementById('drawn').textContent, "
            "[...document.querySelectorAll('#players [aria-rowindex]')].map(r => r.getAttribute('aria-rowindex'))"
            ".join(',')]"))
        print("after scroll, AX gridcells named 1..3 present:",
              [x.get("name", {}).get("value") for x in nodes if role(x) == "gridcell"][:6])
        await cdp.close()
    finally:
        p.terminate()
        srv.shutdown()


asyncio.run(main(sys.argv[1], sys.argv[2]))
