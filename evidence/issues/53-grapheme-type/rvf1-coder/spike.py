"""#53 fix wave 1 spike: type R1/R2 texts through human.keystrokes + human.char_key_events (abx's own events) into a
throwaway Chrome (port 9354, scratch profile, local page on 8854). No real site; Chrome quit after."""
import asyncio, json, subprocess, sys, time, urllib.request
sys.path.insert(0, sys.argv[1])  # <worktree>/abx
from abx import human
from abx.cdp import CDP, CDPError
PORT, WEB = 9354, 8854
PROF = sys.argv[2]
def ws():
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
subprocess.run(["open", "-na", "Google Chrome", "--args", f"--user-data-dir={PROF}", f"--remote-debugging-port={PORT}",
                "--no-first-run", "--no-default-browser-check"])
for _ in range(60):
    time.sleep(0.3)
    try: url = ws(); break
    except OSError: pass
TEXTS = ["foo‍bar", "\U0001F3F4\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F",
         "x\U0001F468‍\U0001F469‍\U0001F467y"]
async def main():
    c = await CDP.connect(url)
    print("browser:", (await c.send("Browser.getVersion"))["product"])
    t = (await c.send("Target.createTarget", {"url": f"http://127.0.0.1:{WEB}/spike-page.html"}))["targetId"]
    s = await c.attach(t)
    await asyncio.sleep(1.5)
    ev = lambda e: c.send("Runtime.evaluate", {"expression": e, "returnByValue": True}, session_id=s)
    for text in TEXTS:
        await ev("document.getElementById('f').focus();document.getElementById('f').value='';LOG.length=0")
        strokes = human.keystrokes(text)
        print(f"== text={text!r} keystrokes={[k.encode('unicode_escape').decode() for k in strokes]}")
        try:
            for k in strokes:
                for e in human.char_key_events(k):
                    await c.send("Input.dispatchKeyEvent", e, session_id=s); await asyncio.sleep(0.03)
        except CDPError as x:
            print("  CDP error:", x)
        d = json.loads((await ev("JSON.stringify({v:document.getElementById('f').value,log:LOG})"))["result"]["value"])
        print("  value:", repr(d["v"]), "ok" if d["v"] == text else "MISMATCH")
        for l in d["log"]:
            if l[0] in ("keydown", "input"): print("   ", json.dumps(l, ensure_ascii=True))
    await c.send("Target.closeTarget", {"targetId": t})
    await c.send("Browser.close")
asyncio.run(main())
