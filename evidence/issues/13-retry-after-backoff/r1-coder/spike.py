"""Spike: is the navigation responseStatus readable from abx's isolated world after a 429? Throwaway Chrome on 9347."""
import asyncio, http.server, json, os, socket, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "abx"))
from abx.cdp import CDP
from abx.chrome import ws_url
from abx.page import Tab

RUN = Path(sys.argv[1]); PORT = 9347; WEB = 8797
class V6(http.server.ThreadingHTTPServer): address_family = socket.AF_INET6
HITS = []
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        HITS.append((time.time(), s.path))
        code = 429 if s.path.startswith("/busy") else 200
        s.send_response(code); s.send_header("Retry-After", "120"); s.send_header("Content-Type", "text/html"); s.end_headers()
        s.wfile.write(b"<title>t</title><p>status page</p>")
    def log_message(s, *a): pass
threading.Thread(target=V6(("::1", WEB), H).serve_forever, daemon=True).start()
env = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0", ABX_AGENT="spike")
ABX = ["uv", "run", "--project", str(Path(__file__).resolve().parents[4] / "abx"), "abx"]
EXPR = "[performance.timeOrigin, (performance.getEntriesByType('navigation')[0] || {}).responseStatus, location.href]"
async def probe():
    cdp = await CDP.connect(ws_url(PORT))
    st = json.loads((RUN / "home/agents/spike.json").read_text())
    tab = Tab(cdp, st["targetId"], await cdp.attach(st["targetId"]))
    v = await tab.eval(EXPR); await cdp.close(); return v
try:
    for path in ["/busy", "/ok", "/busy?2"]:
        p = subprocess.run(ABX + ["open", f"http://[::1]:{WEB}{path}"], env=env, capture_output=True, text=True)
        print(f"$ abx open {path} -> exit {p.returncode}\n{p.stdout}{p.stderr}")
        print("isolated-world eval:", asyncio.run(probe()))
    print("server hits:", HITS)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
