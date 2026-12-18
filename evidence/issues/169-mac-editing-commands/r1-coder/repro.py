"""#169 repro: send human.press_key_events(spec) (from the abx project `uv run --project` points at) to
stealth-check/www/keys.html in a throwaway headless Chrome on port 9341, twice per spec:
  field: Notes focused, value 'hello world', caret 11  -> caret, value and the chord's key events the page saw
  page:  nothing focused, scrolled to 2000             -> scrollY after
Usage: uv run --project <tree>/abx python repro.py <keys.html> [spec ...]"""
import asyncio
import json
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.request

from abx import human
from abx.cdp import CDP

SPECS = ["Meta+ArrowUp", "Meta+ArrowDown", "Meta+ArrowLeft", "Meta+ArrowRight", "Meta+Backspace",
         "Shift+Meta+ArrowLeft", "Alt+ArrowLeft", "Alt+Backspace", "Control+ArrowLeft", "ArrowLeft", "Backspace",
         "Home", "End", "PageDown", "Enter", "Shift+Enter", "Meta+Enter", "Control+Enter", "Alt+Enter", "Space",
         "Meta+Space", "Escape", "Tab"]
READ = "JSON.stringify([notes.selectionStart, notes.selectionEnd, notes.value, Math.round(scrollY), " \
       "st.textContent.split('chord=')[1]])"


async def main(page, specs):
    port, prof = 9341, tempfile.mkdtemp(prefix="abx-169-")
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               f"--remote-debugging-port={port}", f"--user-data-dir={prof}", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version"))["webSocketDebuggerUrl"]
                break
            except OSError:
                time.sleep(0.2)
        cdp = await CDP.connect(ws)
        print("chrome", (await cdp.send("Browser.getVersion"))["product"], "| human.py", human.__file__)
        sid = await cdp.attach((await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"])

        async def run(spec, setup):
            await cdp.send("Page.navigate", {"url": pathlib.Path(page).resolve().as_uri()}, session_id=sid)
            await asyncio.sleep(0.5)
            await cdp.send("Runtime.evaluate", {"expression": setup}, session_id=sid)
            await asyncio.sleep(0.3)
            for e in human.press_key_events(spec):
                await cdp.send("Input.dispatchKeyEvent", e, session_id=sid)
                await asyncio.sleep(0.03)
            await asyncio.sleep(1.0)
            r = await cdp.send("Runtime.evaluate", {"expression": READ, "returnByValue": True}, session_id=sid)
            return json.loads(r["result"]["value"])

        for spec in specs:
            main_down = [e for e in human.press_key_events(spec) if e["type"] != "keyUp"][-1]
            sent = {k: main_down[k] for k in ("type", "text", "commands") if k in main_down}
            s, e, v, _, chord = await run(spec, "notes.focus(); notes.value = 'hello world'; "
                                                "notes.setSelectionRange(11, 11)")
            _, _, _, y, _ = await run(spec, "notes.blur(); scrollTo(0, 2000)")
            print(f"{spec:22} sent {json.dumps(sent):70} field caret={s}-{e} value={v!r} chord={chord} "
                  f"| page scrollY 2000->{y}")
        await cdp.close()
    finally:
        chrome.terminate()


asyncio.run(main(sys.argv[1], sys.argv[2:] or SPECS))
