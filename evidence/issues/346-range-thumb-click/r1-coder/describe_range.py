"""Dump DOM.describeNode(depth -1, pierce) for each range on rangethumb.html, with each node's content quad.
Test-side raw CDP on a throwaway Chrome (not abx). Usage: describe_range.py <worktree> <cdp_port> <web_port> <scratch>"""
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from websockets.sync.client import connect

WT, CDP, WEB, SCR = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
SCR.mkdir(parents=True, exist_ok=True)
(SCR / "profile").mkdir(exist_ok=True)
(SCR / "home").mkdir(exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0",
           ABX_AGENT="it")


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(WT / "abx"), "abx", *a], env=ENV, capture_output=True, text=True,
                       cwd=WT)
    print(f"$ abx {' '.join(a)} -> {p.returncode}\n{p.stdout}{p.stderr}", flush=True)
    return p


srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(WT / "stealth-check/www"),
                        str(SCR / "probe.jsonl"), str(WEB)])
try:
    time.sleep(1)
    abx("open", f"http://127.0.0.1:{WEB}/rangethumb.html?tag=desc")
    abx("snapshot")
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/list", timeout=5).read())
    ws = next(t["webSocketDebuggerUrl"] for t in tabs if t.get("type") == "page" and "rangethumb" in t.get("url", ""))
    with connect(ws, max_size=None) as c:
        n = 0

        def send(method, params=None):
            global n
            n += 1
            c.send(json.dumps({"id": n, "method": method, "params": params or {}}))
            while True:
                m = json.loads(c.recv())
                if m.get("id") == n:
                    return m.get("result", m)

        doc = send("DOM.getDocument", {"depth": -1, "pierce": True})["root"]

        def find(node, pred, out):
            if pred(node):
                out.append(node)
            for ch in node.get("shadowRoots", []) + node.get("children", []):
                find(ch, pred, out)
            return out

        inputs = find(doc, lambda x: x.get("nodeName") == "INPUT", [])
        for inp in inputs:
            d = send("DOM.describeNode", {"backendNodeId": inp["backendNodeId"], "depth": -1, "pierce": True})["node"]

            def dump(x, depth=0):
                q = send("DOM.getContentQuads", {"backendNodeId": x["backendNodeId"]}) if x.get("nodeType") == 1 else {}
                quad = q.get("quads", [None])[0] if q.get("quads") else None
                box = None if not quad else [round(quad[0], 1), round(quad[1], 1), round(quad[2] - quad[0], 1),
                                            round(quad[5] - quad[1], 1)]
                print("  " * depth + f"{x.get('nodeName')} id={x['backendNodeId']} attrs={x.get('attributes')} "
                      f"shadowRootType={x.get('shadowRootType')} pseudoType={x.get('pseudoType')} box={box}")
                for ch in x.get("shadowRoots", []) + x.get("children", []) + x.get("pseudoElements", []):
                    dump(ch, depth + 1)
            dump(d)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR / 'profile'}"], capture_output=True)
    srv.terminate()
