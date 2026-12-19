"""Coder rf1 (#286): capture Accessibility.getFullAXTree of local pages and of each in-process iframe in them, from a
throwaway headless Chrome. Same shape as r1-coder/capture.py: {"page": [...], "frames": [{"owner": id, "nodes": [...]}]}.

usage (worktree root): uv run --project abx python <this> <pages dir> <out dir> page.html...
Headless Chrome on port 9391, fresh temp profile; static server on 127.0.0.1:8841. Never 9222/9333-9335."""
import asyncio, functools, http.server, json, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path

from abx.cdp import CDP

PORT, WEB = 9391, 8841
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


async def capture(cdp, page):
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
    return {"page": nodes, "frames": frames}


async def main(pages_dir, out, pages):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=pages_dir)
    h.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    prof = tempfile.mkdtemp(prefix="abx-rf1-286-")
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
        print("browser:", ws.get("Browser"))
        cdp = await CDP.connect(ws["webSocketDebuggerUrl"])
        for pg in pages:
            cap = await capture(cdp, pg)
            (Path(out) / f"ax_{pg}.json").write_text(json.dumps(cap, indent=1))
            print(pg, len(cap["page"]), "nodes, frames", [len(f["nodes"]) for f in cap["frames"]])
        await cdp.close()
    finally:
        p.terminate()
        srv.shutdown()


asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
