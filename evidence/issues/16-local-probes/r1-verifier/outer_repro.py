#!/usr/bin/env python3
"""Verifier r1 #16: does `outer` (outerWidth/Height) in the probe line drop to [0,0] on plain reloads of a headful
throwaway Chrome (screen locked)? Loads index.html 8 times by Page.navigate only, prints outer/inner per load.
Same setup as verify_probes.py (port 9347, web 8781, throwaway profile)."""
import json, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from websockets.sync.client import connect
ROOT = Path(__file__).resolve().parents[4]; OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / "probe-outer.jsonl"; LOG.write_text("")
PROFILE = Path(tempfile.mkdtemp(prefix="abx-verify16o-", dir="/private/tmp/claude-501"))
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"), str(LOG), "8781"])
ch = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", f"--user-data-dir={PROFILE}",
     "--remote-debugging-port=9347", "--remote-debugging-address=127.0.0.1", "--no-first-run", "about:blank"],
     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def tabs(): return json.loads(urllib.request.urlopen("http://127.0.0.1:9347/json/list", timeout=2).read())
for _ in range(100):
    try:
        if any(t["type"] == "page" for t in tabs()): break
    except OSError: pass
    time.sleep(0.2)
ws = next(t["webSocketDebuggerUrl"] for t in tabs() if t["type"] == "page")
try:
    with connect(ws, max_size=None) as c:
        for i in range(8):
            c.send(json.dumps({"id": i + 1, "method": "Page.navigate", "params": {"url": f"http://127.0.0.1:8781/index.html?tag=o{i}"}}))
            while json.loads(c.recv()).get("id") != i + 1: pass
            time.sleep(2.5)
            ls = [json.loads(x) for x in LOG.read_text().splitlines() if f'"tag":"o{i}"' in x]
            l = max(ls, key=lambda l: l["wall"]) if ls else {}
            print(json.dumps({"load": i, "t": round(time.time(), 1), "outer": l.get("outer"), "inner": l.get("inner"),
                              "vis": l.get("vis"), "focus": l.get("focus")}), flush=True)
finally:
    ch.terminate(); srv.terminate(); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
