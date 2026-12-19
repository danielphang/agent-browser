"""#350 verifier r2: the Done-when chain and the fix wave's claim (closing a tab in between does not cut the chain) on a
throwaway Chrome, pages from stealth-check/www only. Run the same script against a tree's abx (branch or main):

    uv run --project <branch>/abx python repro.py <tree> <out file> [cdp port] [web port]

Each abx call is `uv run --project <tree>/abx abx ...`; argv, exit, stdout, stderr are logged. The harness only reads
Target.getTargets through its own browser connection, opens a page with no opener through /json/new and closes pages
through /json/close. It never attaches to a page."""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from abx.cdp import CDP

TREE, OUT = Path(sys.argv[1]), Path(sys.argv[2])
CDP_PORT = int(sys.argv[3]) if len(sys.argv) > 3 else 9342
WEB_PORT = int(sys.argv[4]) if len(sys.argv) > 4 else 8782
assert CDP_PORT in range(9340, 9350) and WEB_PORT in range(8771, 8800)
BASE = f"http://127.0.0.1:{WEB_PORT}"
WWW = Path(__file__).resolve().parents[4] / "stealth-check" / "www"
RUN = Path(os.environ.get("TMPDIR", "/tmp")) / f"abx-350v2-{TREE.name}-{int(time.time())}"
PROFILE, HOME = RUN / "profile", RUN / "home"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0")
log = OUT.open("w")


def say(s):
    print(s, file=log, flush=True)


def abx(agent, *a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(TREE / "abx"), "abx", *a], env=dict(ENV, ABX_AGENT=agent),
                       capture_output=True, text=True, timeout=180, cwd=TREE)
    say(f"$ ABX_AGENT={agent} abx {' '.join(a)}   [exit {p.returncode}, {time.time() - t0:.1f}s]\n{p.stdout}"
        + (f"--- stderr\n{p.stderr}" if p.stderr.strip() else ""))
    return p


def ref(out, name):
    for line in out.splitlines():
        if f'link "{name}" [' in line:
            return line.split(f'link "{name}" [')[1].split("]")[0]
    return "e0"


def jget(path, method="GET"):
    req = urllib.request.Request(f"http://127.0.0.1:{CDP_PORT}{path}", method=method)
    body = urllib.request.urlopen(req, timeout=5).read()
    try:
        return json.loads(body or b"null")
    except ValueError:
        return body.decode()


def targets():
    async def go():
        cdp = await CDP.connect(jget("/json/version")["webSocketDebuggerUrl"])
        try:
            return (await cdp.send("Target.getTargets"))["targetInfos"]
        finally:
            await cdp.close()
    return [t for t in asyncio.run(go()) if t["type"] == "page"]


def dump(when, names):
    pages = targets()
    say(f"# Target.getTargets page targets {when} (name, url, openerId):")
    for t in pages:
        o = t.get("openerId")
        say(f"#   {names.get(t['targetId'], '?'):<4} {t['url']:<45} opener={names.get(o, o if o is None else 'not open')}")
    return {t["targetId"]: t for t in pages}


def current(agent):
    return json.loads((HOME / "agents" / f"{agent}.json").read_text())["targetId"]


def close(tid, names):
    say(f"# harness closes {names[tid]} through /json/close: {jget(f'/json/close/{tid}')}")
    time.sleep(1)


def chain(agent, start):
    """open start in the agent's window, then the two target=_blank links: start -> tabs2.html -> tabs3.html"""
    abx(agent, "open", start)
    abx(agent, "click", ref(abx(agent, "snapshot").stdout, "Open tab two"))
    abx(agent, "click", ref(abx(agent, "snapshot").stdout, "Open tab three"))


srv = subprocess.Popen([sys.executable, str(TREE / "stealth-check" / "server.py"), str(WWW), str(RUN / "probe.jsonl"),
                        str(WEB_PORT), str(RUN / "headers.jsonl")])
try:
    head = subprocess.run(["git", "-C", str(TREE), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    say(f"# tree={TREE} head={head.stdout.strip() or '(archive of origin/main)'} cdp={CDP_PORT} web={WEB_PORT} www={WWW}")

    say("\n## S1 Done-when: tabs.html -> tabs2.html -> tabs3.html, a /json/new tab, tabs, back, tabs")
    chain("v", f"{BASE}/tabs.html")
    say(f"# /json/new: {jget(f'/json/new?{BASE}/tabs.html?tag=foreign', method='PUT').get('url')}")
    time.sleep(1.5)
    abx("v", "tabs")
    abx("v", "back")
    abx("v", "tabs")

    say("\n## S4 one tab in between closed: A tabs.html?tag=m -> B tabs2 -> C tabs3 (current); close B")
    chain("m", f"{BASE}/tabs.html?tag=m")
    c = current("m")
    pages = targets()
    b = next(t["openerId"] for t in pages if t["targetId"] == c)
    a = next(t["openerId"] for t in pages if t["targetId"] == b)
    names = {a: "A", b: "B", c: "C"}
    dump("before", names)
    close(b, names)
    after = dump("after", names)
    say(f"# claim: C's openerId is now B's opener A -> {after[c].get('openerId') == a}")
    abx("m", "tabs")
    abx("m", "back")
    abx("m", "tabs")

    say("\n## S4b two tabs in between closed: A tabs.html?tag=d -> B (tabs2, then `abx open tabs.html?tag=d2`) -> C tabs2"
        " -> D tabs3 (current); close B, then C")
    abx("d", "open", f"{BASE}/tabs.html?tag=d")
    abx("d", "click", ref(abx("d", "snapshot").stdout, "Open tab two"))
    chain("d", f"{BASE}/tabs.html?tag=d2")
    dd = current("d")
    pages = targets()
    up = [dd]
    while (o := next((t.get("openerId") for t in pages if t["targetId"] == up[-1]), None)) in {t["targetId"] for t in pages}:
        up.append(o)
    names = dict(zip(up, "DCBA"))
    dump("before", names)
    abx("d", "tabs")
    close(up[2], names)
    dump("after closing B", names)
    close(up[1], names)
    after = dump("after closing C", names)
    say(f"# claim: D's openerId is now A, the nearest open ancestor -> {after[dd].get('openerId') == up[3]}")
    abx("d", "tabs")
    abx("d", "back")
    abx("d", "tabs")

    say("\n## S4c the chain's top closed: A tabs.html?tag=r -> B tabs2 -> C tabs3 (current); close A")
    chain("r", f"{BASE}/tabs.html?tag=r")
    c = current("r")
    pages = targets()
    b = next(t["openerId"] for t in pages if t["targetId"] == c)
    a = next(t["openerId"] for t in pages if t["targetId"] == b)
    names = {a: "A", b: "B", c: "C"}
    close(a, names)
    dump("after closing A", names)
    abx("r", "tabs")
    abx("r", "back")
    abx("r", "tabs")
    abx("r", "back")
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"])
    time.sleep(1)
    shutil.rmtree(RUN, ignore_errors=True)
    say("# done")
