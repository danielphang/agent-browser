#!/usr/bin/env python3
"""#187 mechanism check: an execution context id kept from before a cross-site navigation names another context after.

Throwaway Chrome (port 9335, scratch profile, launched by `abx open`), probe server on 8787 serving stealth-check/www.
One CDP session on the agent tab, as abx keeps one per command. Run from the worktree root:

    uv run --project abx python evidence/issues/187-frame-probe/r1-coder/mechanism.py

1. On http://localhost:8787/page2.html: Page.createIsolatedWorld("abx") -> id X; evaluate location.href in X.
2. Page.navigate to http://127.0.0.1:8787/frames.html (another site: another renderer process); wait 2 s.
3. Runtime.evaluate with contextId X again: where does it run now?
4. Page.createIsolatedWorld("abx") again -> id Y; evaluate in Y.
5. Page.createIsolatedWorld("abx") three more times on the same document: the same id each time (the world and its
   context are reused, nothing new is created), so asking before every call costs a round trip and nothing else.
"""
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

ROOT = Path.cwd()
RUN = Path(tempfile.mkdtemp(prefix="abx-187m-"))
LOG = RUN / "probe.jsonl"
WEB = 8787
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="mech187")
ENV.pop("VIRTUAL_ENV", None)
EXPR = "[location.href, document.title, window === top]"


async def probe():
    ws = json.load(urllib.request.urlopen("http://127.0.0.1:9335/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    page = next(t for t in (await cdp.send("Target.getTargets"))["targetInfos"]
                if t["type"] == "page" and "page2.html" in t["url"])
    tid, sid = page["targetId"], await cdp.attach(page["targetId"])

    async def world():
        return (await cdp.send("Page.createIsolatedWorld", {"frameId": tid, "worldName": "abx"}, session_id=sid))[
            "executionContextId"]

    async def run(ctx):
        try:
            r = await cdp.send("Runtime.evaluate", {"expression": EXPR, "returnByValue": True, "contextId": ctx},
                               session_id=sid)
            return r["result"].get("value")
        except CDPError as e:
            return f"CDPError: {e}"

    x = await world()
    print(f"1. on page2.html: createIsolatedWorld -> X={x}; evaluate in X -> {await run(x)}", flush=True)
    await cdp.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/frames.html", "transitionType": "typed"},
                   session_id=sid)
    await asyncio.sleep(2)
    print(f"2. navigated to http://127.0.0.1:{WEB}/frames.html", flush=True)
    print(f"3. evaluate in the kept X={x} -> {await run(x)}", flush=True)
    y = await world()
    print(f"4. createIsolatedWorld again -> Y={y}; evaluate in Y -> {await run(y)}", flush=True)
    print(f"5. createIsolatedWorld three more times -> {[await world() for _ in range(3)]}", flush=True)
    await cdp.close()


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 9335)) == 0:
            sys.exit("port 9335 in use")
    LOG.touch()
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"),
                            str(LOG), str(WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{WEB}/page2.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", "open",
                            f"http://localhost:{WEB}/page2.html"], env=ENV, capture_output=True, text=True, cwd=ROOT)
        print(f"$ abx open http://localhost:{WEB}/page2.html -> exit {p.returncode}: {p.stdout.strip()!r}", flush=True)
        asyncio.run(probe())
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        print(f"run dir: {RUN}")


if __name__ == "__main__":
    main()
