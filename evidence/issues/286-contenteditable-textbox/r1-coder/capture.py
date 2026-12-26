"""Capture Accessibility.getFullAXTree of a local stealth-check/www page and of each in-process iframe in it, from a
throwaway headless Chrome.

usage: uv run --project abx python capture.py <www dir> <out.json> page.html
Writes {"page": [...nodes], "frames": [{"owner": <iframe backend id>, "nodes": [...]}]}.
Headless Chrome on port 9386, profile in a fresh temp dir; static server on 127.0.0.1:8836. Never 9222/9333-9335."""
import asyncio, json, subprocess, sys, tempfile, threading, time, urllib.request, functools, http.server
from pathlib import Path
from abx.cdp import CDP

PORT, WEB = 9386, 8836
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def serve(root):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
    h.log_message = lambda *a: None
    s = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


async def main(www, out, page):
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
        await cdp.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/{page}"}, session_id=sid)
        await asyncio.sleep(1.5)
        nodes = (await cdp.send("Accessibility.getFullAXTree", {}, session_id=sid))["nodes"]
        frames = []
        for n in nodes:
            if n.get("role", {}).get("value") == "Iframe" and "backendDOMNodeId" in n:
                fid = (await cdp.send("DOM.describeNode", {"backendNodeId": n["backendDOMNodeId"]},
                                      session_id=sid))["node"]["frameId"]
                sub = (await cdp.send("Accessibility.getFullAXTree", {"frameId": fid}, session_id=sid))["nodes"]
                frames.append({"owner": n["backendDOMNodeId"], "nodes": sub})
        Path(out).write_text(json.dumps({"page": nodes, "frames": frames}, indent=1))
        print(page, len(nodes), "nodes,", len(frames), "frames", [len(f["nodes"]) for f in frames])
        await cdp.close()
    finally:
        p.terminate()
        srv.shutdown()


asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3]))
