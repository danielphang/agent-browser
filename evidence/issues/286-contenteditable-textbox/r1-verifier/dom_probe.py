"""Verifier r1 (#286): where does `abx type <ref> "Q"` put the text, read from the DOM. A throwaway headless Chrome on
9389 (fresh temp profile), driven by the real abx CLI (ABX_PORT=9389: "the Chrome on that port") and read back with
Runtime.evaluate over a separate CDP connection. Pages: static server 127.0.0.1:8839 over <www>.

usage: uv run --project abx python dom_probe.py <label> <abx project> <www> <page> <out dir>"""
import asyncio, functools, http.server, json, os, re, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path

from abx.cdp import CDP

label, project, www, page, out = sys.argv[1:6]
PORT, WEB = 9389, 8839
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
run = Path(tempfile.mkdtemp(prefix=f"abx-ver286-dom-{label}-"))
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
ENV.update(ABX_PORT=str(PORT), ABX_HOME=str(run / "home"), ABX_PACE="0", ABX_AGENT="ver286")
log = open(Path(out) / f"dom-{label}-{page}.txt", "w")


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", project, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    log.write(f"$ abx {' '.join(a)}\nexit {p.returncode}\n{p.stdout}{p.stderr}\n")
    log.flush()
    return p


async def dom():
    tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list"))
    t = next(t for t in tabs if t["type"] == "page" and page in t["url"])
    cdp = await CDP.connect(t["webSocketDebuggerUrl"])
    r = await cdp.send("Runtime.evaluate", {"expression": "[...document.querySelectorAll('body > [id]')].map("
                                            "e => e.id + ': ' + e.outerHTML.replace(/ style=\"[^\"]*\"/g, ''))"
                                            ".join('\\n')", "returnByValue": True})
    await cdp.close()
    return r["result"]["value"]


h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=www)
h.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
threading.Thread(target=srv.serve_forever, daemon=True).start()
p = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={run / 'prof'}",
                      "--no-first-run", "--no-default-browser-check", "about:blank"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(100):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1)
            break
        except OSError:
            time.sleep(0.1)
    abx("open", f"http://127.0.0.1:{WEB}/{page}")
    s = abx("snapshot").stdout
    log.write("## DOM before\n" + asyncio.run(dom()) + "\n\n")
    refs = re.findall(r'- textbox "[^"]*"[^\[]*\[(e\d+)\]', s)
    for ref in refs:
        abx("type", ref, "Q")
        log.write(f"## DOM after type {ref} Q\n" + asyncio.run(dom()) + "\n\n")
    abx("snapshot")
finally:
    p.terminate()
    srv.shutdown()
    time.sleep(0.5)
    p.kill()
print(open(log.name).read())
