"""#350 verifier r1: `abx tabs` end to end on a throwaway Chrome, local pages only. Run the same script against a tree's
abx (branch or main) to compare:

    uv run --project <branch>/abx python repro.py <tree> <www dir> <out file> [cdp port] [web port]

Each abx call is `uv run --project <tree>/abx abx ...` with its own ABX_AGENT; argv, exit, stdout, stderr are logged.
The harness itself only reads /json/list, opens a page with no opener through /json/new, closes pages through
/json/close, and (scenario S2) asks a list page to window.open three results through its own CDP session, standing in
for a page that opened them. It never sends anything to a page abx is checked on during an `abx tabs` call."""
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

TREE, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
CDP_PORT = int(sys.argv[4]) if len(sys.argv) > 4 else 9340
WEB_PORT = int(sys.argv[5]) if len(sys.argv) > 5 else 8780
assert CDP_PORT in range(9340, 9350) and WEB_PORT in range(8771, 8800)
BASE = f"http://127.0.0.1:{WEB_PORT}"
RUN = Path(os.environ.get("TMPDIR", "/tmp")) / f"abx-350v-{TREE.name}-{int(time.time())}"
PROFILE, HOME = RUN / "profile", RUN / "home"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0")
log = OUT.open("w")


def say(s):
    print(s, file=log, flush=True)


def abx(agent, *a):
    argv = ["uv", "run", "--project", str(TREE / "abx"), "abx", *a]
    t0 = time.time()
    p = subprocess.run(argv, env=dict(ENV, ABX_AGENT=agent), capture_output=True, text=True, timeout=180, cwd=TREE)
    say(f"$ ABX_AGENT={agent} abx {' '.join(a)}   [exit {p.returncode}, {time.time() - t0:.1f}s]\n{p.stdout}"
        + (f"--- stderr\n{p.stderr}" if p.stderr.strip() else ""))
    return p


def ref(out, role, name):
    for line in out.splitlines():
        if f'{role} "{name}" [' in line:
            return line.split(f'{role} "{name}" [')[1].split("]")[0]
    return "e0"


def jget(path, method="GET"):
    return json.loads(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{CDP_PORT}{path}", method=method),
                                             timeout=5).read() or b"null")


def page_targets():
    return [(t["id"], t["url"]) for t in jget("/json/list") if t.get("type") == "page"]


async def browser(fn):
    cdp = await CDP.connect(jget("/json/version")["webSocketDebuggerUrl"])
    try:
        return await fn(cdp)
    finally:
        await cdp.close()


def targets():
    async def go(cdp):
        return (await cdp.send("Target.getTargets"))["targetInfos"]
    return [t for t in asyncio.run(browser(go)) if t["type"] == "page"]


def window_open_from(tid, urls):
    async def go(cdp):
        sid = await cdp.attach(tid)
        for u in urls:
            await cdp.send("Runtime.evaluate", {"expression": f"window.open({u!r}), 1", "userGesture": True},
                           session_id=sid)
            await asyncio.sleep(0.6)
        await cdp.send("Target.detachFromTarget", {"sessionId": sid})
    asyncio.run(browser(go))


def state(agent):
    return json.loads((HOME / "agents" / f"{agent}.json").read_text())


def front():
    return subprocess.run(["lsappinfo", "info", "-only", "bundleid", subprocess.run(
        ["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()], capture_output=True, text=True).stdout.strip()


srv = subprocess.Popen([sys.executable, str(TREE / "stealth-check" / "server.py"), str(WWW), str(RUN / "probe.jsonl"),
                        str(WEB_PORT), str(RUN / "headers.jsonl")])
try:
    say(f"# tree={TREE} head={subprocess.run(['git', '-C', str(TREE), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip() or '(archive of origin/main)'} "
        f"cdp={CDP_PORT} web={WEB_PORT} run={RUN}")
    say(f"# frontmost at start: {front()}")

    say("\n## S1 Done-when: target=_blank chain tabs.html -> tabs2.html -> tabs3.html, a /json/new tab, tabs, back, tabs")
    abx("v", "open", f"{BASE}/tabs.html")
    s = abx("v", "snapshot")
    abx("v", "click", ref(s.stdout, "link", "Open tab two"))
    s = abx("v", "snapshot")
    abx("v", "click", ref(s.stdout, "link", "Open tab three"))
    jget(f"/json/new?{BASE}/tabs.html?tag=foreign", method="PUT")
    time.sleep(1.5)
    say(f"# page targets now: {page_targets()}")
    f0 = front()
    t3 = abx("v", "tabs")
    say(f"# frontmost before/after tabs: {f0!r} / {front()!r}")
    abx("v", "back")
    abx("v", "tabs")
    say(f"# page targets now: {page_targets()}")

    say("\n## S2 siblings: list page L (root, current) window.opens three results 1, 2, 3 (harness CDP, user gesture)")
    abx("w", "open", f"{BASE}/v-list.html")
    L = state("w")["targetId"]
    window_open_from(L, [f"{BASE}/v-h.html?n={n}" for n in (1, 2, 3)])
    time.sleep(1.5)
    say("# Target.getTargets order (page targets, url, openerId):")
    for t in targets():
        say(f"#   {t['url']}  opener={'L' if t.get('openerId') == L else t.get('openerId')}")
    abx("w", "tabs")
    say(f"# agent w state targetId after tabs: {state('w')['targetId']} (L={L})")
    abx("w", "back")
    abx("w", "tabs")

    say("\n## S3 another agent o: own window tabs.html -> tabs2.html; v's and o's listings")
    abx("o", "open", f"{BASE}/tabs.html")
    s = abx("o", "snapshot")
    abx("o", "click", ref(s.stdout, "link", "Open tab two"))
    abx("v", "tabs")
    abx("o", "tabs")

    say("\n## S4 a closed middle tab: agent m tabs.html -> tabs2.html -> tabs3.html, the harness closes tabs2, then tabs, back")
    abx("m", "open", f"{BASE}/tabs.html?tag=m")
    s = abx("m", "snapshot")
    abx("m", "click", ref(s.stdout, "link", "Open tab two"))
    s = abx("m", "snapshot")
    abx("m", "click", ref(s.stdout, "link", "Open tab three"))
    cur = state("m")["targetId"]
    mid = next(t.get("openerId") for t in targets() if t["targetId"] == cur)
    say(f"# harness closes the middle tab {mid}: " + urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/close/{mid}", timeout=5).read().decode())
    time.sleep(1)
    abx("m", "tabs")
    abx("m", "back")
    abx("m", "tabs")

    say("\n## S5 a fresh agent with no window yet: tabs")
    n0 = len(page_targets())
    abx("fresh", "tabs")
    say(f"# page targets before/after: {n0} / {len(page_targets())}")

    say("\n## S6 a title with a newline and the marker text in it")
    abx("t", "open", f"{BASE}/v-title.html")
    abx("t", "tabs")
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"])
    time.sleep(1)
    shutil.rmtree(RUN, ignore_errors=True)
    say("# done")
