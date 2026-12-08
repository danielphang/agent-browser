#!/usr/bin/env python3
"""After each `abx open` (main's abx), list the live execution context ids 1..24 of the tab and what each one is:
href, top or frame, main world (page script globals visible) or another world. Throwaway Chrome on 9335, www on 8787.
Usage: ctxmap.py <abx project dir> <www dir> <url>...   (the first url launches Chrome)"""
import asyncio
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from abx.cdp import CDP, CDPError

PROJECT, WWWSRC, URLS = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
RUN = Path(tempfile.mkdtemp(prefix="abx-187c-"))
WLOG = RUN / "world.log"
WEB = 8787
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="c187", ABX_WORLD_LOG=str(WLOG))
ENV.pop("VIRTUAL_ENV", None)
EXPR = ("[location.href.replace(/^https?:\\/\\//, ''), window === top ? 'top' : 'frame', "
        "(typeof cdpProbe === 'function' || typeof q !== 'undefined' || typeof other !== 'undefined') ? 'main' : 'other']")


async def ctxmap():
    ws = json.load(urllib.request.urlopen("http://127.0.0.1:9335/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    page = next(t for t in (await cdp.send("Target.getTargets"))["targetInfos"] if t["type"] == "page"
                and not t["url"].startswith("chrome"))
    sid = await cdp.attach(page["targetId"])
    live = []
    for k in range(1, 25):
        try:
            r = await cdp.send("Runtime.evaluate", {"expression": EXPR, "returnByValue": True, "contextId": k},
                               session_id=sid)
            live.append(f"{k}={'/'.join(r['result']['value'])}")
        except CDPError:
            pass
    await cdp.close()
    return live


def abx(*a):
    WLOG.write_text("")
    p = subprocess.run(["uv", "run", "--project", str(PROJECT), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    url = next((ln for ln in p.stdout.splitlines() if ln.startswith("url=")), p.stdout.strip()[:100])
    print(f"$ abx {' '.join(a)}\n  exit={p.returncode} {url}", flush=True)
    for ln in WLOG.read_text().splitlines():
        if "created" in ln or "CDPError" in ln:
            print(f"    | {ln}", flush=True)
    return p


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 9335)) == 0:
            sys.exit("port 9335 in use")
    log = RUN / "probe.jsonl"
    log.touch()
    srv = subprocess.Popen([sys.executable, str(WWWSRC.parent / "server.py"), str(WWWSRC), str(log), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{WEB}/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        for u in URLS:
            abx("open", u)
            time.sleep(1.0)
            print("  live contexts: " + "  ".join(asyncio.run(ctxmap())), flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"run dir: {RUN}")


if __name__ == "__main__":
    main()
