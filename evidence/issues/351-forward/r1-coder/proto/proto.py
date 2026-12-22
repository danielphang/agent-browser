"""Prototype for #351: what navigation type hist-c shows after a raw Page.navigateToHistoryEntry forward."""
import asyncio, json, os, subprocess, sys, time, urllib.request
from pathlib import Path
from abx.cdp import CDP

WT = Path("/Users/dphang/dev/agent-browser-wt/issue-351")
S = Path(sys.argv[1])
CDP_PORT, WEB = 9340, 8780
BASE = f"http://127.0.0.1:{WEB}"
env = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(S / "profile"), ABX_HOME=str(S / "home"),
           ABX_PACE="0", ABX_AGENT="proto")
D = urllib.request.build_opener(urllib.request.ProxyHandler({}))
srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(WT / "stealth-check/www"),
                        str(S / "probe.jsonl"), str(WEB)])


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(WT / "abx"), "abx", *a], env=env, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)} -> exit {p.returncode}\n{p.stdout}{p.stderr}", flush=True)
    return p.stdout


def ref(out, name):
    import re
    m = re.search(rf'link "{name}" \[(e\d+)\]', out)
    return m[1]


async def forward():
    ws = json.loads(D.open(f"http://127.0.0.1:{CDP_PORT}/json/version").read())["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    tid = json.loads((S / "home/agents/proto.json").read_text())["targetId"]
    sid = await cdp.attach(tid)
    h = await cdp.send("Page.getNavigationHistory", session_id=sid)
    print("history before:", h["currentIndex"], [e["url"] for e in h["entries"]], flush=True)
    await cdp.send("Page.navigateToHistoryEntry", {"entryId": h["entries"][h["currentIndex"] + 1]["id"]}, session_id=sid)
    await cdp.close()


try:
    time.sleep(1)
    for run in range(2):
        tag = f"p{run}"
        abx("open", f"{BASE}/hist-a.html?tag={tag}")
        abx("click", ref(abx("snapshot"), "Next: History B"))
        abx("click", ref(abx("snapshot"), "Next: History C"))
        abx("text")
        abx("back")
        abx("text")
        asyncio.run(forward())
        time.sleep(2)
        abx("text")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={S / 'profile'}"])
    srv.terminate()
