#!/usr/bin/env python3
"""Verifier r1, issue #16: try to break the A4/A11/B3 probes outside t_abx.py.

Throwaway Chrome (own profile under the scratch dir, CDP port 9347, never 9222/9333/9334/9335) + stealth-check/server.py
on 127.0.0.1:8781. Harness CDP calls here are test code, not abx. Each case loads index.html?tag=<case>, does one thing,
then reads that page's latest probe line from the probe log. Prints one JSON line per case.

  uv run --project abx python evidence/issues/16-local-probes/r1-verifier/verify_probes.py <outdir> [--headless]
"""
import json, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from websockets.sync.client import connect

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
HEADLESS = "--headless" in sys.argv
PORT, WEB = 9347, 8781
BASE = f"http://127.0.0.1:{WEB}"
LOG = OUT / ("probe-headless.jsonl" if HEADLESS else "probe-headful.jsonl"); LOG.write_text("")
PROFILE = Path(tempfile.mkdtemp(prefix="abx-verify16-", dir="/private/tmp/claude-501"))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"), str(LOG), str(WEB)])
flags = [f"--user-data-dir={PROFILE}", f"--remote-debugging-port={PORT}", "--remote-debugging-address=127.0.0.1",
         "--no-first-run", "--no-default-browser-check"] + (["--headless=new"] if HEADLESS else [])
chrome = subprocess.Popen([CHROME, *flags, "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
_id = 0


def tabs():
    return json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=2).read())


for _ in range(100):
    try:
        if any(t["type"] == "page" for t in tabs()):
            break
    except OSError:
        pass
    time.sleep(0.2)
ws = next(t["webSocketDebuggerUrl"] for t in tabs() if t["type"] == "page")
c = connect(ws, max_size=None)


def send(method, params=None):
    global _id
    _id += 1
    c.send(json.dumps({"id": _id, "method": method, "params": params or {}}))
    while True:
        m = json.loads(c.recv())
        if m.get("id") == _id:
            return m


def latest(tag, need=lambda l: True, timeout=6):
    end = time.time() + timeout
    while time.time() < end:
        ls = [json.loads(x) for x in LOG.read_text().splitlines() if x.startswith("{")]
        ls = [l for l in ls if l.get("tag") == tag and need(l)]
        if ls:
            return max(ls, key=lambda l: l["wall"])
        time.sleep(0.3)
    return None


def load(tag, extra=""):
    send("Page.navigate", {"url": f"{BASE}/index.html?tag={tag}{extra}"})
    return latest(tag, lambda l: l.get("ctx"))


def a4_bad(l):  # same rule as t_abx.py
    h = l.get("hw") or {}
    gl, (ow, oh), (iw, ih) = h.get("gl") or "", l["outer"], l["inner"]
    return [k for k, bad in [("gl", not gl or re.search(r"swiftshader|llvmpipe|software", gl, re.I)),
                             ("screen", h.get("screen") in (None, [800, 600])), ("outer", ow < iw or oh <= ih),
                             ("notif", (h.get("notif"), h.get("notifQuery")) not in
                              {("default", "prompt"), ("granted", "granted"), ("denied", "denied")})] if bad]


def report(case, l, **kw):
    row = {"case": case, "headless": HEADLESS, **kw,
           "a4_bad": a4_bad(l) if l else "no probe line", "hw": l and l.get("hw"),
           "outer": l and l.get("outer"), "inner": l and l.get("inner"),
           "ctx_diff": l and (l.get("ctx") or {}).get("diff"), "b3": l and l.get("b3")}
    print(json.dumps(row), flush=True)


def main_eval(expr):
    return send("Runtime.evaluate", {"expression": expr, "returnByValue": True})


try:
    send("Page.enable")
    # baseline: just load
    report("baseline", load("base"))

    # B3 abx-style: isolated world evaluate + resolveNode/callFunctionOn in the isolated world (what abx/page.py does)
    load("iso")
    ctx = send("Page.createIsolatedWorld", {"frameId": send("Page.getFrameTree")["result"]["frameTree"]["frame"]["id"],
                                            "worldName": "abx"})["result"]["executionContextId"]
    r1 = send("Runtime.evaluate", {"expression": "document.querySelector('h1').textContent", "contextId": ctx,
                                   "returnByValue": True})
    doc = send("DOM.getDocument")["result"]["root"]["nodeId"]
    h1 = send("DOM.querySelector", {"nodeId": doc, "selector": "h1"})["result"]["nodeId"]
    obj = send("DOM.resolveNode", {"nodeId": h1, "executionContextId": ctx})["result"]["object"]["objectId"]
    r2 = send("Runtime.callFunctionOn", {"objectId": obj, "returnByValue": True,
                                         "functionDeclaration": "function(){return this.getBoundingClientRect().width + document.title}"})
    time.sleep(1.5)
    report("b3_isolated_world_like_abx", latest("iso"), eval=r1.get("result"), call=r2.get("result"))

    # B3: same callFunctionOn but the node resolved in the MAIN world (no executionContextId) -> must be foreign
    load("maincall")
    doc = send("DOM.getDocument")["result"]["root"]["nodeId"]
    h1 = send("DOM.querySelector", {"nodeId": doc, "selector": "h1"})["result"]["nodeId"]
    obj = send("DOM.resolveNode", {"nodeId": h1})["result"]["object"]["objectId"]
    r = send("Runtime.callFunctionOn", {"objectId": obj, "returnByValue": True,
                                        "functionDeclaration": "function(){return this.getBoundingClientRect().width}"})
    time.sleep(1.5)
    report("b3_main_world_callFunctionOn", latest("maincall"), call=r.get("result"))

    # B3: playwright / puppeteer sourceURL signatures in the main world -> must be foreign
    for tag, src in [("pw", "__playwright_evaluation_script__"), ("pptr", "pptr:evaluate;foo")]:
        load(tag)
        r = main_eval(f"document.querySelector('h1').textContent\n//# sourceURL={src}")
        time.sleep(1.5)
        report(f"b3_main_world_sourceURL_{tag}", latest(tag), eval=r.get("result"))

    # B3: main-world evaluate that spoofs the page's own origin as sourceURL (adversarial; expected to evade)
    load("spoof")
    r = main_eval(f"document.querySelector('h1').textContent\n//# sourceURL={BASE}/probe.js")
    time.sleep(1.5)
    report("b3_main_world_sourceURL_spoofed_origin", latest("spoof"), eval=r.get("result"))

    # B3: main-world evaluate touching only an unhooked API (location.href) -> not seen (coverage limit)
    load("unhooked")
    r = main_eval("location.href + navigator.userAgent")
    time.sleep(1.5)
    report("b3_main_world_unhooked_api", latest("unhooked"), eval=r.get("result"))

    # A11: stealth-plugin style init script (main frame + frames, not workers) overriding navigator.languages
    sid = send("Page.addScriptToEvaluateOnNewDocument", {"source":
        "Object.defineProperty(Navigator.prototype,'languages',{get(){return ['fr-FR','fr']},configurable:true});"})
    report("a11_init_script_languages_override", load("inject"), add=sid.get("result"))
    send("Page.removeScriptToEvaluateOnNewDocument", {"identifier": sid["result"]["identifier"]})

    # A11: Emulation override (what abx must never do; B7) -> does the probe see it?
    send("Emulation.setUserAgentOverride", {"userAgent": "Mozilla/5.0 (X11; Linux x86_64) Fake/1.0", "platform": "Linux x86_64"})
    report("a11_emulation_ua_override", load("emul"))
    send("Emulation.setUserAgentOverride", {"userAgent": ""})
finally:
    try:
        c.close()
    except Exception:
        pass
    chrome.terminate(); srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
