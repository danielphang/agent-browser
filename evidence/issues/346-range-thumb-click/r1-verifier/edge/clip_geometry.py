"""#346 verifier r1: on edge2.html, read the clipping box, the Clipped range's own box and its thumb's box over a raw CDP
connection (test code, not abx), and what Chrome hit-tests at the thumb's inner-60% corners.
    uv run --project <abx> python clip_geometry.py <stealth-check dir> <cdp port> <web port> <scratch>"""
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path
from websockets.sync.client import connect
SC, CDP, WEB, SCR = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
for d in ("profile", "home"):
    (SCR / d).mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0")
srv = subprocess.Popen([sys.executable, str(SC / "server.py"), str(Path(__file__).parent / "www"), str(SCR / "p.jsonl"), str(WEB)])
try:
    time.sleep(1)
    subprocess.run(["uv", "run", "--project", str(SC.parent / "abx"), "abx", "open", f"http://127.0.0.1:{WEB}/edge2.html"], env=ENV, check=True, capture_output=True)
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/list").read())
    ws = next(t["webSocketDebuggerUrl"] for t in tabs if "edge2.html" in t.get("url", ""))
    with connect(ws, max_size=None) as c:
        n = [0]
        def send(m, p):
            n[0] += 1; c.send(json.dumps({"id": n[0], "method": m, "params": p}))
            while (r := json.loads(c.recv())).get("id") != n[0]: pass
            return r.get("result", r)
        def walk(node, host=None):
            a = dict(zip(node.get("attributes", [])[::2], node.get("attributes", [])[1::2]))
            if a.get("id") in ("clipbox", "clip"): yield a["id"], node["backendNodeId"]
            host = a.get("id") if node.get("nodeName") == "INPUT" else host
            if host == "clip" and a.get("id") == "thumb": yield "thumb", node["backendNodeId"]
            for ch in node.get("shadowRoots", []) + node.get("children", []): yield from walk(ch, host)
        def box(b):
            q = send("DOM.getContentQuads", {"backendNodeId": b})["quads"][0]; return [q[0], q[1], q[2] - q[0], q[5] - q[1]]
        ids = dict(walk(send("DOM.getDocument", {"depth": -1, "pierce": True})["root"]))
        boxes = {k: box(v) for k, v in ids.items()}
        for k, v in boxes.items(): print(f"{k:8} box x,y,w,h = {[round(t, 1) for t in v]}")
        x, y, w, h = boxes["thumb"]
        names = {v: k for k, v in ids.items()}
        for fy in (0.2, 0.3, 0.5, 0.7, 0.8):
            px, py = x + 0.5 * w, y + fy * h
            hit = send("DOM.getNodeForLocation", {"x": int(px), "y": int(py), "includeUserAgentShadowDOM": True})["backendNodeId"]
            d = send("DOM.describeNode", {"backendNodeId": hit})["node"]
            print(f"thumb point fy={fy}: ({px:.1f}, {py:.1f}) hits {names.get(hit, d['nodeName'])}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR / 'profile'}"], capture_output=True)
    srv.terminate()
