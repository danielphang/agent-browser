"""Test code: the agent tab's target id, its main frame's id (Page.getFrameTree), and whether Chrome makes an isolated
world for each. Usage: frameid.py <port> <target id>, run with the abx project's interpreter."""
import asyncio
import json
import sys
import urllib.request

from abx.cdp import CDP, CDPError


async def main():
    port, tid = sys.argv[1], sys.argv[2]
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    c = await CDP.connect(json.load(opener.open(f"http://127.0.0.1:{port}/json/version"))["webSocketDebuggerUrl"])
    sid = await c.attach(tid)
    frame = (await c.send("Page.getFrameTree", session_id=sid))["frameTree"]["frame"]
    print(f"  target id     : {tid}\n  main frame id : {frame['id']}  url {frame['url']}")
    for name, fid in (("target id", tid), ("main frame id", frame["id"])):
        try:
            r = await c.send("Page.createIsolatedWorld", {"frameId": fid, "worldName": "probe"}, session_id=sid)
            print(f"  createIsolatedWorld(frameId={name}) -> {r}")
        except CDPError as e:
            print(f"  createIsolatedWorld(frameId={name}) -> CDPError {e}")
    await c.close()


asyncio.run(main())
