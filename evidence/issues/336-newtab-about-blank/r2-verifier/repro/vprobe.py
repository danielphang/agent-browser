"""#336 verifier probe: the issue's flow plus paths the unit tests and t_abx do not cover, on a real Chrome.
Usage: uv run --project <abx project dir> python vprobe.py <abx project dir> <out file> [cases]
Throwaway Chrome on CDP 9342 (own profile, ABX_PACE=0), local server on 8792. Cases (comma list, default all):
  blank       target=_blank link to /slow20 (sent after 20 s): click, tabs, snapshot, text, back
  arrive      the same, then wait 21 s: snapshot, text, tabs
  leave       the same, then `open /done` from the loading tab, snapshot
  jsopen      a button that window.open()s /slow20
  opener      target=_blank rel=opener link to /slow20
  openset     a button: w = window.open(''); 50 ms later w.location = '/slow20' (popup filled in later)
  download    target=_blank link to /file (Content-Disposition: attachment, sent at once)
  dlslow      target=_blank link to /fileslow (attachment, sent after 5 s)
  refused     target=_blank link to a port nobody listens on (Chrome's error page)
  nocontent   target=_blank link to /204
  openempty   a button that window.open()s nothing (a blank popup no one fills)
  linkblank   target=_blank link to about:blank
  aboutblank  `open about:blank`, snapshot, text
  fresh       6 fresh agents whose first command is `snapshot`, 4 whose first command is `text`
  held        (r2 verifier) same tab: open /blank, open /slow40 (sent after 40 s; the open returns first), then text,
              snapshot while Chrome holds the page (#235), then back
  held90      (r2 verifier, not in the default list) the same with /slow90: the open (30 s) and text (15 s call
              timeout) both end before the page comes, so text and snapshot read a page Chrome still holds
After each click: Target.getTargets url/title and Page.getNavigationHistory of every new page target (raw CDP)."""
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
ALL = "blank,arrive,leave,jsopen,opener,openset,openempty,linkblank,download,dlslow,refused,nocontent,aboutblank,fresh,held"
CASES = (sys.argv[3] if len(sys.argv) > 3 else ALL).split(",")
PORT, WEB, DEAD = 9342, 8792, 8799
RUN = pathlib.Path(tempfile.mkdtemp(prefix="v336-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0"}
SITE = f"http://127.0.0.1:{WEB}"
LOG = OUT.open("w")
# as t_abx does (#290): Chrome reads the profile's Preferences at launch, so downloads land here, never ~/Downloads
DOWNLOADS = RUN / "downloads"
for d in (RUN / "profile" / "Default", DOWNLOADS):
    d.mkdir(parents=True, exist_ok=True)
(RUN / "profile" / "Default" / "Preferences").write_text(json.dumps(
    {"download": {"default_directory": str(DOWNLOADS), "prompt_for_download": False}}))


def log(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")
    LOG.flush()


LINKS = {
    "/blank": '<a href="/slow20" target="_blank">New tab page</a>',
    "/opener": '<a href="/slow20" target="_blank" rel="opener">New tab page</a>',
    "/jsopen": '<button onclick="window.open(\'/slow20\')">New tab page</button>',
    "/openset": '<button onclick="const w = window.open(\'\'); setTimeout(() => { w.location.href = \'/slow20\' }, 50)">'
                'New tab page</button>',
    "/download": '<a href="/file" target="_blank">New tab page</a>',
    "/dlslow": '<a href="/fileslow" target="_blank">New tab page</a>',
    "/refused": f'<a href="http://127.0.0.1:{DEAD}/x" target="_blank">New tab page</a>',
    "/nocontent": '<a href="/204" target="_blank">New tab page</a>',
    "/openempty": '<button onclick="window.open()">New tab page</button>',
    "/linkblank": '<a href="about:blank" target="_blank">New tab page</a>',
}


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        log(f"  [server] GET {self.path}")
        time.sleep({"/slow20": 20, "/slow40": 40, "/slow90": 90, "/fileslow": 5}.get(self.path, 0))
        if self.path == "/204":
            self.send_response(204)
            self.end_headers()
            return
        if self.path in ("/file", "/fileslow"):
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Disposition", 'attachment; filename="v336.bin"')
            self.end_headers()
            self.wfile.write(b"x" * 100)
            return
        body = f"<!doctype html><title>{self.path}</title><p>page {self.path}</p>{LINKS.get(self.path, '')}"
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
    out = (p.stdout + p.stderr).replace(SITE, "SITE")
    log(f"$ abx {' '.join(a).replace(SITE, 'SITE')}  [exit {p.returncode}] [{time.time() - t0:.1f}s]\n{out}".rstrip("\n"))
    return p


def ws_url():
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]


class Raw:
    def __init__(self, ws):
        self.ws, self.n = ws, 0

    async def send(self, method, params=None, sid=None):
        self.n += 1
        msg = {"id": self.n, "method": method, "params": params or {}, **({"sessionId": sid} if sid else {})}
        await self.ws.send(json.dumps(msg))
        while True:
            r = json.loads(await asyncio.wait_for(self.ws.recv(), 10))
            if r.get("id") == self.n:
                return r.get("result", r.get("error"))


async def pages():
    async with connect(ws_url(), max_size=None) as ws:
        return {t["targetId"] for t in (await Raw(ws).send("Target.getTargets"))["targetInfos"] if t["type"] == "page"}


async def inspect(before, label):
    async with connect(ws_url(), max_size=None) as ws:
        raw = Raw(ws)
        for t in (await raw.send("Target.getTargets"))["targetInfos"]:
            if t["type"] == "page" and t["targetId"] not in before:
                sid = (await raw.send("Target.attachToTarget", {"targetId": t["targetId"], "flatten": True}))["sessionId"]
                h = await raw.send("Page.getNavigationHistory", sid=sid)
                ents = [e.get("url") for e in h.get("entries", [])]
                log(f"  [raw {label}] target url={t['url']!r} title={t['title']!r}; history currentIndex="
                    f"{h.get('currentIndex')} entries={ents}".replace(SITE, "SITE"))
                await raw.send("Target.detachFromTarget", {"sessionId": sid})


def ref(out):
    line = next((l for l in out.splitlines() if '"New tab page" [e' in l), "[e0]")
    return line.split("[")[-1].split("]")[0]


async def click_case(name, page):
    agent = f"v-{name}"
    log(f"\n## case {name}")
    abx("open", f"{SITE}{page}", agent=agent)
    s = abx("snapshot", agent=agent)
    before = await pages()
    abx("click", ref(s.stdout), agent=agent)
    await inspect(before, "after click")
    return agent, before


async def case(name):
    if name == "aboutblank":
        log("\n## case aboutblank")
        for c in (["open", "about:blank"], ["snapshot"], ["text"]):
            abx(*c, agent="v-aboutblank")
        return
    if name == "fresh":
        log("\n## case fresh")
        for i in range(6):
            abx("snapshot", agent=f"v-fresh-s{i}")
        for i in range(4):
            abx("text", agent=f"v-fresh-t{i}")
        return
    if name in ("held", "held90"):
        log(f"\n## case {name}")
        slow = "/slow90" if name == "held90" else "/slow40"
        for c in (["open", f"{SITE}/blank"], ["open", f"{SITE}{slow}"], ["text"], ["snapshot"], ["back"]):
            abx(*c, agent=f"v-{name}")
        return
    page = {"blank": "/blank", "arrive": "/blank", "leave": "/blank"}.get(name, f"/{name}")
    agent, before = await click_case(name, page)
    if name == "arrive":
        await asyncio.sleep(21)
        await inspect(before, "after 21 s")
        for c in (["snapshot"], ["text"], ["tabs"]):
            abx(*c, agent=agent)
        return
    if name == "leave":
        abx("open", f"{SITE}/done", agent=agent)
        abx("snapshot", agent=agent)
        return
    for c in (["tabs"], ["snapshot"], ["text"]):
        abx(*c, agent=agent)
    if name in ("dlslow",):
        await asyncio.sleep(6)
        await inspect(before, "after 6 s")
        for c in (["tabs"], ["snapshot"]):
            abx(*c, agent=agent)
    abx("back", agent=agent)
    abx("snapshot", agent=agent)


srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), Site)
threading.Thread(target=srv.serve_forever, daemon=True).start()
log(f"# tree {TREE} ({pathlib.Path(TREE).parent.joinpath('SHA').read_text().strip() if pathlib.Path(TREE).parent.joinpath('SHA').exists() else '?'}); cases {CASES}")
try:
    for c in CASES:
        asyncio.run(case(c))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    try:
        home_dl = sorted(p.name for p in pathlib.Path("~/Downloads").expanduser().iterdir() if p.name.startswith("v336"))
    except OSError as e:
        home_dl = f"unreadable: {e}"
    log(f"# downloads in the run's folder: {sorted(os.listdir(DOWNLOADS))}; v336* in ~/Downloads: {home_dl}")
    log(f"# run dir: {RUN}")
