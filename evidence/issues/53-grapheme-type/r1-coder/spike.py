"""#53 spike: what a throwaway Chrome (port 9353, scratch profile, local page on 8853) fires for one
Input.dispatchKeyEvent keyDown whose text is a whole grapheme cluster. No real site; Chrome killed after."""
import asyncio, json, subprocess, sys, time, urllib.request
sys.path.insert(0, sys.argv[1])  # <worktree>/abx
from abx.cdp import CDP, CDPError
PORT, WEB = 9353, 8853
PROF = sys.argv[2]
def ws():
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
subprocess.run(["open", "-na", "Google Chrome", "--args", f"--user-data-dir={PROF}", f"--remote-debugging-port={PORT}",
                "--no-first-run", "--no-default-browser-check"])
for _ in range(60):
    time.sleep(0.3)
    try: url = ws(); break
    except OSError: pass
# (text, key) pairs: which `key` survives for a multi-code-point text, and which chunks of a >3-unit cluster CDP takes
CLUSTERS = [(c, c) for c in ["\U0001F600", "\U00020000", "\u2764\uFE0F", "e\u0301", "\U0001F44D\U0001F3FD",
                             "\U0001F1EF\U0001F1F5", "\U0001F468\u200d\U0001F469\u200d\U0001F467",
                             "\U0001F3F3\uFE0F\u200d\U0001F308", "1\uFE0F\u20E3", "abc", "\U0001F468\u200d",
                             "\u200d", "\U0001F3FD"]]
CLUSTERS += [("\u2764\uFE0F", "\u2764"), ("\u2764\uFE0F", "Unidentified"), ("e\u0301", "e"),
             ("\U0001F468\u200d", "\U0001F468")]
def kd(text, key):
    return [{"type": "keyDown", "key": key, "code": "", "windowsVirtualKeyCode": 0, "modifiers": 0, "text": text},
            {"type": "keyUp", "key": key, "code": "", "windowsVirtualKeyCode": 0, "modifiers": 0}]
async def main():
    c = await CDP.connect(url)
    print("browser:", (await c.send("Browser.getVersion"))["product"])
    t = (await c.send("Target.createTarget", {"url": f"http://127.0.0.1:{WEB}/spike-page.html"}))["targetId"]
    s = await c.attach(t)
    await asyncio.sleep(1.5)
    ev = lambda e: c.send("Runtime.evaluate", {"expression": e, "returnByValue": True}, session_id=s)
    for cl, key in CLUSTERS:
        await ev("document.getElementById('f').focus();document.getElementById('f').value='';LOG.length=0")
        cps = " ".join(f"U+{ord(x):04X}" for x in cl)
        print(f"== text={cl!r} [{cps}] utf16={len(cl.encode('utf-16-le'))//2} key={key!r}")
        try:
            for e in kd(cl, key):
                await c.send("Input.dispatchKeyEvent", e, session_id=s); await asyncio.sleep(0.05)
        except CDPError as x:
            print("  CDP error:", x)
        d = json.loads((await ev("JSON.stringify({v:document.getElementById('f').value,log:LOG})"))["result"]["value"])
        print("  value:", repr(d["v"]), "ok" if d["v"] == cl else "MISMATCH")
        for l in d["log"]: print("   ", l)
    await c.send("Target.closeTarget", {"targetId": t})
asyncio.run(main())
