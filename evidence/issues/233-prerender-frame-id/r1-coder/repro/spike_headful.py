"""#233 spike: why integration check 216 saw no prerender and no navigation in t_abx.py's headful Chrome (screen
locked). abx launches its own headful throwaway Chrome (ABX_PROFILE in a temp dir, free port), as in t_abx.py; local
pages only, never 9222/9335/8771. Usage:

    uv run --no-sync --project <abx project dir> python spike_headful.py <abx project dir> <www dir> <link name>

with <link name> "First result" (prerender candidate) or "Second result" (none).

Prints each abx command, Chrome's targets (all types, read from a browser-level connection that attaches to nothing),
the server's GETs with their Sec-Purpose header, and the list page's visibility (read last, test code).
"""
import asyncio
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

PROJ, WWW, LINK = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORT, WPORT = free_port(), free_port()
assert PORT not in (9222, 9335) and WPORT != 8771
RUN = Path(tempfile.mkdtemp(prefix="abx-233h-"))
BASE = f"http://127.0.0.1:{WPORT}"
ENV = dict(os.environ, ABX_HOME=str(RUN / "home"), ABX_PORT=str(PORT), ABX_PROFILE=str(RUN / "prof"), ABX_PACE="0")
srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(RUN / "probe.jsonl"), str(WPORT),
                        str(RUN / "headers.jsonl")])
T0 = time.time()


def abx(*argv):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--no-sync", "--project", str(PROJ), "abx", *argv], env=ENV, capture_output=True,
                       text=True, timeout=180)
    print(f"[t={t0 - T0:5.1f}] $ abx {' '.join(argv)}\n{p.stdout.rstrip()}\n[exit {p.returncode} after "
          f"{time.time() - t0:.1f} s]", flush=True)
    return p.stdout


def targets(label):
    """Every target Chrome lists, from a browser-level connection that attaches to no tab (test code)."""
    from websockets.sync.client import connect
    ws = json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
        f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
    with connect(ws, max_size=None, proxy=None) as c:
        c.send(json.dumps({"id": 1, "method": "Target.getTargets", "params": {"filter": [{}]}}))
        infos = json.loads(c.recv())["result"]["targetInfos"]
    print(f"[t={time.time() - T0:5.1f}] targets {label}:")
    for t in infos:
        if t["type"] in ("page", "tab"):
            print(f"    {t['type']:5s} subtype={t.get('subtype', '-'):9s} attached={t['attached']!s:5s} {t['url']}")


def gets():
    print("server GETs:")
    for line in (RUN / "headers.jsonl").read_text().splitlines():
        rec = json.loads(line)
        purpose = next((v for k, v in rec["headers"] if k.lower() == "sec-purpose"), "")
        print(f"    t={rec['wall'] / 1000 - T0:5.1f} {rec['path']}" + (f"  (Sec-Purpose: {purpose})" if purpose else ""))


async def visibility(tid):
    from abx.cdp import CDP
    ws = json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
        f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
    c = await CDP.connect(ws)
    sid = await c.attach(tid)
    frame = (await c.send("Page.getFrameTree", session_id=sid))["frameTree"]["frame"]
    w = (await c.send("Page.createIsolatedWorld", {"frameId": frame["id"], "worldName": "probe"}, session_id=sid))
    r = await c.send("Runtime.evaluate", {"expression": "[location.href, document.visibilityState, document.hasFocus()]",
                                          "returnByValue": True, "contextId": w["executionContextId"]}, session_id=sid)
    print(f"tab (test code, read last): {r['result']['value']} main frame id == target id: {frame['id'] == tid}")
    await c.close()


try:
    print(f"abx project {PROJ}; link {LINK!r}; frontmost: "
          f"{subprocess.run(['lsappinfo', 'info', '-only', 'bundleid', subprocess.run(['lsappinfo', 'front'], capture_output=True, text=True).stdout.strip()], capture_output=True, text=True).stdout.strip()}")
    abx("open", BASE + "/prerender.html")
    abx("click", re.search(r'button "Search" \[(e\d+)\]', abx("snapshot")).group(1))
    time.sleep(8)
    targets("8 s after the Search click (results loaded with no abx command running)")
    s = abx("snapshot")
    abx("click", re.search(rf'link "{LINK}" \[(e\d+)\]', s).group(1))
    targets("after the link click")
    time.sleep(5)
    abx("snapshot")
    targets("5 s later")
    gets()
    tid = json.loads((RUN / "home" / "agents" / "main.json").read_text())["targetId"]
    asyncio.run(visibility(tid))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'prof'}"])
    srv.kill()
    time.sleep(1)
    shutil.rmtree(RUN, ignore_errors=True)
