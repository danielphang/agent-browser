"""#283 probe: what DOM.describeNode(depth -1, pierce) and the AX tree show under a date/time input.
usage: probe.py <worktree>   (throwaway Chrome on 9346, local server on 8791)"""
import asyncio, json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

WT = Path(sys.argv[1])
sys.path.insert(0, str(WT / "abx"))
from abx.cdp import CDP  # noqa: E402

RUN = Path(tempfile.mkdtemp(prefix="abx283p-"))
ENV = dict(os.environ, ABX_PORT="9346", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="r283")
srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(WT / "stealth-check/www"),
                        str(RUN / "log.jsonl"), "8791"])


def walk(n, d=0):
    attrs = n.get("attributes", [])
    print("  " * d, n.get("nodeName"), n.get("backendNodeId"), dict(zip(attrs[::2], attrs[1::2])),
          n.get("shadowRootType", ""), n.get("pseudoType", ""), repr(n.get("nodeValue", ""))[:20])
    for s in n.get("shadowRoots", []):
        walk(s, d + 1)
    for c in n.get("children", []):
        walk(c, d + 1)


async def main():
    ws = json.load(urllib.request.urlopen("http://127.0.0.1:9346/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    tid = next(t["targetId"] for t in (await cdp.send("Target.getTargets"))["targetInfos"]
               if t["type"] == "page" and "dates.html" in t["url"])
    sid = (await cdp.send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
    for sel in ['input[aria-label="Tee date"]', 'input[aria-label="Tee time"]', 'input[aria-label="Season"]']:
        obj = (await cdp.send("Runtime.evaluate", {"expression": f"document.querySelector('{sel}')"},
                              session_id=sid))["result"]
        n = (await cdp.send("DOM.describeNode", {"objectId": obj["objectId"], "depth": -1, "pierce": True},
                            session_id=sid))["node"]
        print("=====", sel)
        walk(n)


try:
    subprocess.run(["uv", "run", "--project", str(WT / "abx"), "abx", "open", "http://127.0.0.1:8791/dates.html"],
                   env=ENV, cwd=WT)
    asyncio.run(main())
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
