"""#336 prototype: what Chrome shows about a new tab whose first navigation (to a slow site) is still pending.
Usage: uv run --project <abx> python probe.py <abx project dir> <out dir> [cases]
Chrome on 9341 (throwaway profile, ABX_PACE=0), local server on 8790. Cases (comma list):
  blank        /blank links target=_blank to /slow20 (answers after 20 s)
  blankopener  the same with rel=opener;  jsopen: a button that window.open()s /slow20
  fast         /fast links target=_blank to /done (answers at once)
  agentblank   abx's own fresh window (Target.createTarget about:blank), no click
  write        a button whose handler does window.open('').document.write(...)
  writeblank   the same with window.open('about:blank')
  nocontent    /nocontent links target=_blank to /204 (204 No Content: nothing ever commits)
For each new tab: the target url/title every 100 ms during the click, then Target.getTargets, Page.getNavigationHistory,
Page.getFrameTree and an isolated-world read of the page; then `abx snapshot`.
probe-main-pending.txt = cases blank,fast; probe-main-edges.txt = agentblank,write,writeblank,nocontent (both on main
b9638e64, Chrome 159.0.8154.112)."""
import asyncio
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

from websockets.asyncio.client import connect

TREE, OUT = sys.argv[1], pathlib.Path(sys.argv[2])
CASES = sys.argv[3].split(",") if len(sys.argv) > 3 else ["blank", "blankopener", "jsopen", "fast"]
OUT.mkdir(parents=True, exist_ok=True)
PORT, WEB = 9341, 8790
RUN = pathlib.Path(tempfile.mkdtemp(prefix="p336-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0"}
SITE = f"http://127.0.0.1:{WEB}"
LOG = (OUT / "probe-log.txt").open("w")


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")
    LOG.flush()


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        log(f"GET {self.path} at {time.time():.2f}")
        secs = {"/slow20": 20}.get(self.path, 0)
        time.sleep(secs)
        extra = {"/blank": '<a href="/slow20" target="_blank">New tab page</a>',
                 "/blankopener": '<a href="/slow20" target="_blank" rel="opener">New tab page</a>',
                 "/jsopen": '<button onclick="window.open(\'/slow20\')">New tab page</button>',
                 "/fast": '<a href="/done" target="_blank">New tab page</a>',
                 "/write": '<button onclick="window.open(\'\').document.write(\'<p>written by opener</p>\')">New tab page</button>',
                 "/writeblank": '<button onclick="window.open(\'about:blank\').document.write(\'<p>written by opener</p>\')">New tab page</button>',
                 "/nocontent": '<a href="/204" target="_blank">New tab page</a>'}.get(self.path, "")
        if self.path == "/204":
            self.send_response(204)
            self.end_headers()
            return
        body = f"<!doctype html><title>{self.path}</title><p>took {secs} s</p>{extra}"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


def abx(*a, agent):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=dict(ENV, ABX_AGENT=agent),
                       capture_output=True, text=True, timeout=200)
    log(f"$ abx {' '.join(a)}  [exit {p.returncode}] [{time.time() - t0:.2f}s]\n{p.stdout}{p.stderr}")
    return p


class Raw:
    def __init__(self, ws):
        self.ws, self.n = ws, 0

    async def send(self, method, params=None, sid=None):
        self.n += 1
        msg = {"id": self.n, "method": method, "params": params or {}}
        if sid:
            msg["sessionId"] = sid
        await self.ws.send(json.dumps(msg))
        while True:
            r = json.loads(await asyncio.wait_for(self.ws.recv(), 10))
            if r.get("id") == self.n:
                return r.get("result", r.get("error"))


PAGE_JS = ("JSON.stringify({href: location.href, ready: document.readyState, nav: performance.getEntriesByType("
           "'navigation').map(e => [e.name, e.type, e.responseStatus]), hist: history.length, origin: "
           "performance.timeOrigin, now: performance.now(), title: document.title, opener: !!window.opener, "
           "body: document.body ? document.body.outerHTML.length : -1})")


async def inspect(raw, tid, label):
    targets = (await raw.send("Target.getTargets"))["targetInfos"]
    info = next(t for t in targets if t["targetId"] == tid)
    log(f"[{label}] target: {json.dumps({k: info[k] for k in ('url', 'title', 'openerId', 'attached', 'canAccessOpener') if k in info})}")
    sid = (await raw.send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
    log(f"[{label}] history: {json.dumps(await raw.send('Page.getNavigationHistory', sid=sid))}")
    tree = await raw.send("Page.getFrameTree", sid=sid)
    log(f"[{label}] frameTree.frame: {json.dumps(tree['frameTree']['frame'])}")
    w = await raw.send("Page.createIsolatedWorld", {"frameId": tree["frameTree"]["frame"]["id"], "worldName": "abx"},
                       sid=sid)
    ev = await raw.send("Runtime.evaluate", {"expression": PAGE_JS, "returnByValue": True,
                                             "contextId": w["executionContextId"]}, sid=sid)
    log(f"[{label}] page: {ev.get('result', ev).get('value', ev)}")


async def watch(raw, before, stop, label):
    """Every 100 ms: the url/title Chrome gives each new page target."""
    seen = None
    while not stop.is_set():
        for t in (await raw.send("Target.getTargets"))["targetInfos"]:
            if t["type"] == "page" and t["targetId"] not in before:
                cur = (t["url"], t["title"])
                if cur != seen:
                    log(f"[{label}] t+{time.time():.2f} new target url={t['url']!r} title={t['title']!r}")
                    seen = cur
        await asyncio.sleep(0.1)


def ref(out, name):
    line = next((l for l in out.splitlines() if f'"{name}" [e' in l), "[e0]")
    return line.split("[")[-1].split("]")[0]


async def case(name):
    agent = f"p-{name}"
    if name == "agentblank":
        abx("snapshot", agent=agent)
        ws_url = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
        tid = json.loads((RUN / "home" / "agents" / f"{agent}.json").read_text())["targetId"]
        async with connect(ws_url, max_size=None) as ws:
            await inspect(Raw(ws), tid, "agentblank")
        return
    abx("open", f"{SITE}/{name}", agent=agent)
    s = abx("snapshot", agent=agent)
    ws_url = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
    async with connect(ws_url, max_size=None) as ws:
        raw = Raw(ws)
        before = {t["targetId"] for t in (await raw.send("Target.getTargets"))["targetInfos"]}
        stop = asyncio.Event()
        w = asyncio.create_task(watch(raw, before, stop, name))
        await asyncio.to_thread(abx, "click", ref(s.stdout, "New tab page"), agent=agent)
        stop.set()
        await w
    async with connect(ws_url, max_size=None) as ws:
        raw = Raw(ws)
        new = [t for t in (await raw.send("Target.getTargets"))["targetInfos"]
               if t["type"] == "page" and t["targetId"] not in before]
        for t in new:
            await inspect(raw, t["targetId"], f"{name} after click")
    abx("snapshot", agent=agent)
    if name in ("blank", "blankopener", "jsopen"):
        await asyncio.sleep(18)
        async with connect(ws_url, max_size=None) as ws:
            raw = Raw(ws)
            for t in new:
                await inspect(raw, t["targetId"], f"{name} after the slow page arrived")
        abx("snapshot", agent=agent)


srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Site)
threading.Thread(target=srv.serve_forever, daemon=True).start()
try:
    for c in CASES:
        asyncio.run(case(c))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    log(f"run dir: {RUN}")
