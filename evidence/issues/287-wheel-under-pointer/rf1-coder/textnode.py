"""rf1 coder: does DOM.getNodeForLocation return a Text node, and does WHEEL_JS (SCROLLER_JS with `own`) throw on it?
Throwaway headless Chrome on 9394, page server on 8844 over the scratch www (stealth-check/www's upload.html and
far.html). For points over text on each page: the hit node's type and name, then WHEEL_JS run on it through abx's own
Tab.call (the target passed as in _wheel_point).
usage: uv run --project abx python textnode.py <www dir> <server.py> <abx page module dir: unused, the abx env decides>"""
import asyncio, json, shutil, signal, subprocess, sys, time, urllib.request
from abx.cdp import CDP, CDPError
from abx import page
WWW, SERVER = sys.argv[1], sys.argv[2]
prof = WWW + "/../exp/prof-text"
shutil.rmtree(prof, ignore_errors=True)
srv = subprocess.Popen([sys.executable, SERVER, WWW, WWW + "/../exp/probe-text.jsonl", "8844"])
ch = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                       "--remote-debugging-port=9394", f"--user-data-dir={prof}", "--window-size=1200,800",
                       "--no-first-run", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)

async def main():
    ws = json.load(urllib.request.urlopen("http://127.0.0.1:9394/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    tid = next(t["targetId"] for t in (await cdp.send("Target.getTargets"))["targetInfos"] if t["type"] == "page")
    tab = page.Tab(cdp, tid, await cdp.attach(tid))
    for url, sel in (("upload.html", "label"), ("far.html", "#st")):
        await tab.send("Page.navigate", {"url": f"http://127.0.0.1:8844/{url}"})
        await asyncio.sleep(1.5)
        r = await tab.send("Runtime.evaluate", {"expression": f"""(() => {{ const e = document.querySelector('{sel}');
          const t = [...e.childNodes].find(n => n.nodeType === 3 && n.textContent.trim()); const g = document.createRange();
          g.selectNodeContents(t); const b = g.getBoundingClientRect(); return [b.x + 3, b.y + b.height / 2]; }})()""",
                                                "returnByValue": True})
        x, y = r["result"]["value"]
        node, frame = await tab.hit_at(x, y)
        d = (await tab.send("DOM.describeNode", {"backendNodeId": node}))["node"]
        try:
            got = await tab.call(node, page.WHEEL_JS, {"objectId": await tab._object(node)})
        except CDPError as e:
            got = f"CDPError: {e}"
        print(f"{url} text of {sel} at ({x:.0f},{y:.0f}): hit nodeType={d['nodeType']} nodeName={d['nodeName']!r} "
              f"-> WHEEL_JS: {got}")
    await cdp.close()
try:
    asyncio.run(main())
finally:
    ch.send_signal(signal.SIGTERM); ch.wait(10); srv.terminate()
