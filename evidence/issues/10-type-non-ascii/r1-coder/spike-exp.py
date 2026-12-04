import asyncio, json, subprocess, sys, time, urllib.request
sys.path.insert(0, "/Users/dphang/dev/agent-browser-wt/issue-10/abx")
from abx.cdp import CDP
PORT=9341
PROF="/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/i10/prof"
def ws():
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
try: url=ws()
except OSError:
    subprocess.run(["open","-na","Google Chrome","--args",f"--user-data-dir={PROF}",f"--remote-debugging-port={PORT}","--no-first-run","--no-default-browser-check"])
    for _ in range(50):
        time.sleep(0.3)
        try: url=ws(); break
        except OSError: pass
VARIANTS=json.loads(sys.argv[1])
async def main():
    c=await CDP.connect(url)
    t=(await c.send("Target.createTarget",{"url":"http://127.0.0.1:8799/page.html"}))["targetId"]
    s=await c.attach(t)
    await asyncio.sleep(1.5)
    ev=lambda e: c.send("Runtime.evaluate",{"expression":e,"returnByValue":True},session_id=s)
    await ev("document.getElementById('f').focus()")
    for name, seq in VARIANTS:
        await ev("document.getElementById('f').value='';LOG.length=0")
        for e in seq:
            await c.send("Input.dispatchKeyEvent", e, session_id=s); await asyncio.sleep(0.05)
        r=await ev("JSON.stringify({v:document.getElementById('f').value,log:LOG})")
        print("==",name); d=json.loads(r["result"]["value"]); print("value:",repr(d["v"]))
        for l in d["log"]: print("  ",l)
    await c.send("Target.closeTarget",{"targetId":t})
asyncio.run(main())
