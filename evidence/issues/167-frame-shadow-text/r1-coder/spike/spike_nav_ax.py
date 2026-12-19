"""#167 spike: poll Accessibility.getFullAXTree every 50 ms while the tab navigates to a page whose server answers after
2 s, then while that page replaces itself with location.href (same slow server). Does the AX read ever raise?"""
import asyncio, json, os, threading, time, http.server
from pathlib import Path
from abx import chrome
from abx.cdp import CDP, CDPError
from abx.page import Tab


class Slow(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        time.sleep(2)
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(b"<title>slow " + self.path.encode() + b"</title><p>slow page</p><iframe srcdoc='<p>in frame</p>'></iframe>"
                         b"<script>if (!location.search) setTimeout(() => location.href = '/again?1', 300)</script>")

    def log_message(self, *a):
        pass


async def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8791), Slow)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    home = Path(os.environ["ABX_HOME"])
    tid = json.loads((home / "agents" / f"{os.environ['ABX_AGENT']}.json").read_text())["targetId"]
    cdp = await CDP.connect(chrome.ws_url(int(os.environ["ABX_PORT"])))
    tab = Tab(cdp, tid, await cdp.attach(tid))
    await tab.send("Page.navigate", {"url": "http://127.0.0.1:8791/first", "transitionType": "typed"})
    t0, ok, errors, roots = time.monotonic(), 0, [], []
    while time.monotonic() - t0 < 6:
        try:
            nodes = (await tab.send("Accessibility.getFullAXTree"))["nodes"]
            ok += 1
            name = nodes[0].get("name", {}).get("value") if nodes else None
            if not roots or roots[-1][1] != name:
                roots.append((round(time.monotonic() - t0, 2), name, len(nodes)))
        except CDPError as e:
            errors.append((round(time.monotonic() - t0, 2), str(e)[:120]))
        await asyncio.sleep(0.05)
    print(f"reads ok={ok} errors={len(errors)}")
    print("root name changes (t, name, nodes):", roots)
    print("errors:", errors[:10])
    await cdp.close()
    srv.shutdown()

asyncio.run(main())
