"""#347 verifier round 1: the issue's Done-when on stealth-check/www/drag.html, read straight from the page, plus edge
cases on vdrag.html (this folder's www/), with one abx tree. Run it once with the branch's abx and once with main's
(`git archive d2c53a0c abx`) for the main-vs-branch comparison.

    uv run --project <abx project> python vrepro.py <abx project dir> <worktree> <label> <out.jsonl> [only]

`only`: run just the scenarios whose name contains it.

Ports: CDP 9340, web 8780 (this lane's ad hoc range). www = the worktree's stealth-check/www plus this folder's www/
pages (copied into a scratch folder). Each scenario: `abx open` a fresh load, `abx snapshot`, then after this script
adds an event logger in the page's main world over its own CDP session (test code on a throwaway Chrome, not abx),
the abx commands; then the page's log and state are read the same way. One JSON line per scenario."""
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

proj, root, label, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3], Path(sys.argv[4])
ONLY = sys.argv[5] if len(sys.argv) > 5 else ""
sys.path.insert(0, str(proj))
from abx.cdp import CDP  # noqa: E402

CDP_PORT, WEB_PORT = 9340, 8780
scratch = Path(tempfile.mkdtemp(prefix=f"v347-{label}-"))
env = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(scratch / "profile"), ABX_HOME=str(scratch / "home"),
           ABX_PACE="0", ABX_AGENT="v347")
BASE = f"http://127.0.0.1:{WEB_PORT}"
REF = re.compile(r'^\s*- (\S+) "(.*?)".*?\[((?:f\d+)?e\d+)\]')
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
LOGGER = """(() => { if (window.VLOG) { VLOG.length = 0; return 'reset'; } window.VLOG = [];
for (const t of ['pointerdown','pointermove','pointerup','pointercancel','mousedown','mouseup','click','dragstart'])
  addEventListener(t, ev => { if (t === 'pointermove' && !ev.buttons) return; if (VLOG.length > 3000) return;
    VLOG.push({t, id: ev.target.id || ev.target.textContent?.slice(0, 20) || ev.target.nodeName, tr: ev.isTrusted,
      button: ev.button, buttons: ev.buttons, pressure: ev.pressure, pt: ev.pointerType, x: ev.clientX, y: ev.clientY,
      ts: Math.round(ev.timeStamp)}); }, true);
addEventListener('message', ev => { if (ev.data && ev.data.vlog) VLOG.push(...ev.data.vlog); }); return 'added'; })()"""
STATE = """JSON.stringify({url: location.href, log: window.VLOG || [], vlog: window.LOG || [],
  order: document.getElementById('order')?.textContent, offset: document.getElementById('offset')?.textContent,
  volume: document.getElementById('volume')?.textContent, errands: document.getElementById('errand-order')?.textContent,
  sel: String(getSelection()), dragstyle: window.DRAGSTYLE || null})"""


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(proj), "abx", *a], env=env, capture_output=True, text=True,
                       timeout=120)
    return {"argv": ["abx", *a], "exit": p.returncode, "out": p.stdout.strip(), "err": p.stderr.strip()}


def find(snap, role, name, frame=""):
    for line in snap.splitlines():
        if (m := REF.match(line)) and m[1] == role and m[2] == name and m[3].startswith(frame):
            return m[3]
    return "e0"


async def page(expr):
    ws = json.loads(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/version").read())["webSocketDebuggerUrl"]
    tid = json.loads((scratch / "home" / "agents" / "v347.json").read_text())["targetId"]
    cdp = await CDP.connect(ws)
    try:
        sid = await cdp.attach(tid)
        r = await cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}, session_id=sid)
        return r["result"].get("value")
    finally:
        await cdp.close()


def scenario(name, url, steps, note=""):
    """steps: list of (role, name) lookups → abx args, given the snapshot text."""
    if ONLY not in name:
        return
    rec = {"label": label, "scenario": name, "note": note, "cmds": []}
    rec["cmds"].append(abx("open", f"{BASE}/{url}"))
    snap = abx("snapshot")
    rec["cmds"].append({**snap, "out": snap["out"][:3000]})
    rec["logger"] = asyncio.run(page(LOGGER))
    for step in steps:
        rec["cmds"].append(abx(*step(snap["out"])))
    time.sleep(0.5)
    state = json.loads(asyncio.run(page(STATE)))
    rec["state"] = state
    with out.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"[{label}] {name}: exits={[c['exit'] for c in rec['cmds']]} "
          f"lines={[(c['out'] + c['err']).splitlines()[0][:110] if (c['out'] + c['err']) else '' for c in rec['cmds'][2:]]}",
          flush=True)


def S(role, name):
    return lambda snap: find(snap, role, name)


def main():
    www = scratch / "www"
    shutil.copytree(root / "stealth-check" / "www", www)
    for p in (Path(__file__).parent / "www").iterdir():
        shutil.copy(p, www / p.name)
    srv = subprocess.Popen([sys.executable, str(root / "stealth-check" / "server.py"), str(www),
                            str(scratch / "probe.jsonl"), str(WEB_PORT)])
    try:
        time.sleep(0.7)
        t = lambda n: S("StaticText", f"Task {n}")
        for i in range(3):
            scenario(f"drag.html list {i}", f"drag.html?tag=v{i}",
                     [lambda s: ["drag", t(3)(s), "--to", t(1)(s)]])
            scenario(f"drag.html map {i}", f"drag.html?tag=vm{i}",
                     [lambda s: ["drag", S("StaticText", "Drag the map to see more stores")(s), "--by", "150", "-60"]])
            scenario(f"drag.html slider {i}", f"drag.html?tag=vs{i}",
                     [lambda s: ["drag", S("slider", "Volume")(s), "--by", "200", "0"]])
            scenario(f"drag.html html5 {i}", f"drag.html?tag=vh{i}",
                     [lambda s: ["drag", S("StaticText", "Errand A")(s), "--to", S("StaticText", "Errand C")(s)]])
        scenario("drag.html confirm dismiss", "drag.html?tag=vc&confirm",
                 [lambda s: ["drag", t(3)(s), "--to", t(1)(s)]])
        scenario("drag.html confirm accept", "drag.html?tag=vca&confirm",
                 [lambda s: ["drag", t(3)(s), "--to", t(1)(s), "--dialog", "accept"]])
        c = lambda n: S("StaticText", n)
        scenario("vdrag click (pointerdown props)", "vdrag.html", [lambda s: ["click", c("Card one")(s)]])
        scenario("vdrag props", "vdrag.html", [lambda s: ["drag", c("Card one")(s), "--to", c("Card two")(s)]])
        scenario("vdrag draggable=TRUE", "vdrag.html", [lambda s: ["drag", c("Upper card")(s), "--by", "0", "120"]],
                 "draggable attribute in upper case")
        scenario("vdrag ancestor draggable, child draggable=false", "vdrag.html",
                 [lambda s: ["drag", c("Inner handle")(s), "--by", "0", "120"]])
        scenario("vdrag --to a target under a fixed banner", "vdrag.html",
                 [lambda s: ["click", c("Covered target")(s)], lambda s: ["drag", c("Card one")(s), "--to", c("Covered target")(s)]],
                 "click is the guard reference")
        for i in range(3):
            scenario(f"vdrag --to a target clipped by its scroll box {i}", "vdrag.html",
                     [lambda s: ["drag", c("Card one")(s), "--to", c("Clip two")(s)]],
                     "Clip two is half under the box's bottom edge; Below the box sits under the hidden half")
        scenario("vdrag --by 0 0", "vdrag.html", [lambda s: ["drag", c("Card one")(s), "--by", "0", "0"]])
        scenario("vdrag --by 0 5000", "vdrag.html", [lambda s: ["drag", c("Card one")(s), "--by", "0", "5000"]])
        scenario("vdrag text twice", "vdrag.html", [
            lambda s: ["drag", c("Some plain selectable text that a drag selects, a paragraph with nothing special "
                                 "about it at all.")(s), "--by", "150", "0"],
            lambda s: ["drag", c("Some plain selectable text that a drag selects, a paragraph with nothing special "
                                 "about it at all.")(s), "--by", "0", "60"]])
        for fr, kind in (("f1", "same-origin"), ("f2", "cross-site")):
            scenario(f"vdrag {kind} frame pad --by 80 0", "vdrag.html",
                     [lambda s, fr=fr: ["drag", find(s, "StaticText", "Frame pad", fr), "--by", "80", "0"]])
            scenario(f"vdrag {kind} frame draggable=true", "vdrag.html",
                     [lambda s, fr=fr: ["drag", find(s, "StaticText", "Frame draggable", fr), "--by", "0", "60"]])
            scenario(f"vdrag {kind} frame link", "vdrag.html",
                     [lambda s, fr=fr: ["drag", find(s, "link", "Frame link", fr), "--by", "0", "60"]])
            scenario(f"vdrag Card one --to the {kind} frame pad", "vdrag.html",
                     [lambda s, fr=fr: ["drag", c("Card one")(s), "--to", find(s, "StaticText", "Frame pad", fr)]])
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)


main()
