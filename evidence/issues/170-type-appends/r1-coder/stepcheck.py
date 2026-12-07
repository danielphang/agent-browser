"""#170 design check: what Meta+ArrowDown and Meta+ArrowRight (human.press_key_events, branch table) do in each kind
of field, focused with the caret at 1, in a throwaway headless Chrome on 9344; then a typed '9' shows where the next
character lands. Grounds END_KEY_JS's choice: Meta+ArrowRight for a one-line field, Meta+ArrowDown for a multi-line
one, nothing for date/time inputs (an arrow steps them). email has no selection API, so where its caret was before the
chord is not readable: its row shows only where the character lands after it.
`cbin`/`cbta` model an ARIA combobox (input / textarea) as the WAI-ARIA APG pattern describes its keys: ArrowDown, with
any modifier, moves to the next suggestion and puts it in the box (preventDefault).
Usage: uv run --project <tree>/abx python stepcheck.py"""
import asyncio
import json
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

from abx import human
from abx.cdp import CDP

PAGE = ("<input id=text value='San Francisco'><input id=search type=search value='golf'>"
        "<input id=email type=email value='a@b.co'><input id=url type=url value='https://x.io'>"
        "<input id=tel type=tel value='555 0100'><input id=pw type=password value='hunter2'>"
        "<input id=number type=number value=57><input id=date type=date value=2026-12-07>"
        "<input id=time type=time value=10:30><textarea id=ta>line one\nline two</textarea>"
        "<div id=ce contenteditable>Hello there</div>"
        "<input id=cbin role=combobox aria-autocomplete=list value='San Jose'>"
        "<textarea id=cbta role=combobox aria-autocomplete=list>San Jose</textarea>"
        "<script>for (const cb of [cbin, cbta]) cb.addEventListener('keydown', e => {"
        " if (e.key === 'ArrowDown') { e.preventDefault(); cb.value = 'Santa Clara'; } });</script>")
READ = ("(() => { const e = document.activeElement; return JSON.stringify({value: e.value ?? e.textContent, "
        "caret: (() => { try { return e.selectionStart; } catch { return null; } })()}); })()")
FIELDS = ("text", "search", "email", "url", "tel", "pw", "number", "date", "time", "ta", "ce", "cbin", "cbta")


async def main():
    port, prof = 9344, tempfile.mkdtemp(prefix="abx-170-step-")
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

        async def read():
            r = await cdp.send("Runtime.evaluate", {"expression": READ}, session_id=sid)
            return json.loads(r["result"]["value"])

        for chord in ("Meta+ArrowDown", "Meta+ArrowRight"):
            print(f"\n== {chord}:", json.dumps([{k: e[k] for k in ("type", "key", "modifiers", "commands") if k in e}
                                                for e in human.press_key_events(chord)]))
            for el in FIELDS:
                await cdp.send("Page.navigate", {"url": "data:text/html," + urllib.parse.quote(PAGE)}, session_id=sid)
                await asyncio.sleep(0.5)
                setup = (f"const e = document.getElementById('{el}'); e.focus(); "
                         "try { e.setSelectionRange(1, 1); } catch {} "
                         "if (e.isContentEditable) getSelection().collapse(e.firstChild, 1);")
                await cdp.send("Runtime.evaluate", {"expression": setup}, session_id=sid)
                before = await read()
                for e in human.press_key_events(chord):
                    await cdp.send("Input.dispatchKeyEvent", e, session_id=sid)
                    await asyncio.sleep(0.06)
                await asyncio.sleep(0.3)
                after = await read()
                for e in human.char_key_events("9"):
                    await cdp.send("Input.dispatchKeyEvent", e, session_id=sid)
                await asyncio.sleep(0.2)
                typed = (await read())["value"]
                print(f"{el:7} before {json.dumps(before):45} after {json.dumps(after):50} then '9' {typed!r}")
        await cdp.close()
    finally:
        chrome.terminate()


asyncio.run(main())
