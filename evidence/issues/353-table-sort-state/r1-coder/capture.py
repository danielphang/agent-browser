"""Capture Accessibility.getFullAXTree of stealth-check/www/table.html from a throwaway headless Chrome (#353).

usage: uv run --project abx python capture.py <www dir> <out dir>
Headless Chrome on port 9341, profile in a fresh temp dir; static server on 127.0.0.1:8791. Never 9222/9333-9335.
Writes the tree before any click (ax-table-initial.json) and after two clicks on the Points button (ax-table.json,
the page sorted descending by Points), and prints the Points header's AX node, to show what Chrome reports for it.
The clicks here are main-world element.click() calls: this script builds a test fixture and is not abx."""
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


async def main(www, out):
    out = Path(out)
    srv = serve(www)
    prof = tempfile.mkdtemp(prefix="abx-cap-")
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
        t = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
        sid = await cdp.attach(t)
        await cdp.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/table.html"}, session_id=sid)
        await asyncio.sleep(1.5)
        nodes = (await cdp.send("Accessibility.getFullAXTree", {}, session_id=sid))["nodes"]
        (out / "ax-table-initial.json").write_text(json.dumps(nodes, indent=1))
        for _ in range(2):
            await cdp.send("Runtime.evaluate", {"expression": "document.querySelector('[data-key=points]').click()"},
                           session_id=sid)
            await asyncio.sleep(0.3)
        nodes = (await cdp.send("Accessibility.getFullAXTree", {}, session_id=sid))["nodes"]
        (out / "ax-table.json").write_text(json.dumps(nodes, indent=1))
        sort = (await cdp.send("Runtime.evaluate", {"expression": "[...document.querySelectorAll('th')].filter("
                                                                  "t => t.hasAttribute('aria-sort')).map(t => "
                                                                  "t.textContent + '=' + t.getAttribute('aria-sort'))",
                                                    "returnByValue": True}, session_id=sid))["result"]["value"]
        print("page aria-sort:", sort)
        roles = {}
        for x in nodes:
            r = x.get("role", {}).get("value")
            roles[r] = roles.get(r, 0) + 1
        print("roles:", {r: roles[r] for r in ("columnheader", "rowheader", "table", "row", "cell") if r in roles})
        points = next(x for x in nodes if x.get("role", {}).get("value") == "columnheader"
                      and x.get("name", {}).get("value", "").startswith("Points"))
        print("Points columnheader AX node:", json.dumps(points, indent=1))
        print("property names on every columnheader:", sorted({p["name"] for x in nodes
                                                               if x.get("role", {}).get("value") == "columnheader"
                                                               for p in x.get("properties", [])}))
        await cdp.close()
    finally:
        p.terminate()
        srv.shutdown()


asyncio.run(main(sys.argv[1], sys.argv[2]))
