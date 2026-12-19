"""#350 rf1 coder: reproduce finding V350-1 (a closed middle tab) on a throwaway Chrome, local pages only, and log the
openerId Chrome reports for each page target before and after the middle tab closes.

    uv run --project abx python <this file> <out file>      (from the worktree root; CDP 9341, web 8781)
"""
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

TREE, OUT = Path.cwd(), Path(sys.argv[1])
CDP_PORT, WEB_PORT = 9341, 8781
BASE = f"http://127.0.0.1:{WEB_PORT}"
RUN = Path(os.environ.get("TMPDIR", "/tmp")) / f"abx-350rf1-{int(time.time())}"
PROFILE, HOME = RUN / "profile", RUN / "home"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0",
           ABX_AGENT="m")
log = OUT.open("w")


def say(s):
    print(s, file=log, flush=True)


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(TREE / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, timeout=180, cwd=TREE)
    say(f"$ abx {' '.join(a)}   [exit {p.returncode}]\n{p.stdout}" + (f"--- stderr\n{p.stderr}" if p.stderr.strip() else ""))
    return p


def ref(out, name):
    for line in out.splitlines():
        if f'link "{name}" [' in line:
            return line.split(f'link "{name}" [')[1].split("]")[0]


def jget(path):
    return json.loads(urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}{path}", timeout=5).read() or b"null")


def page_targets():
    async def go():
        cdp = await CDP.connect(jget("/json/version")["webSocketDebuggerUrl"])
        try:
            return (await cdp.send("Target.getTargets"))["targetInfos"]
        finally:
            await cdp.close()
    return [t for t in asyncio.run(go()) if t["type"] == "page"]


def dump(when):
    pages = page_targets()
    name = {t["targetId"]: t["url"].rsplit("/", 1)[-1] for t in pages}
    say(f"# Target.getTargets page targets {when} (url, targetId, openerId):")
    for t in pages:
        o = t.get("openerId")
        say(f"#   {name[t['targetId']]:<16} {t['targetId']}  opener={o} ({name.get(o, 'not an open page')})")
    return pages


srv = subprocess.Popen([sys.executable, str(TREE / "stealth-check" / "server.py"), str(TREE / "stealth-check" / "www"),
                        str(RUN / "probe.jsonl"), str(WEB_PORT), str(RUN / "headers.jsonl")])
try:
    say(f"# head={subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True, cwd=TREE).stdout.strip()}"
        f" cdp={CDP_PORT} web={WEB_PORT}")
    abx("open", f"{BASE}/tabs.html")
    say(f"# {jget('/json/version')['Browser']}")
    abx("click", ref(abx("snapshot").stdout, "Open tab two"))
    abx("click", ref(abx("snapshot").stdout, "Open tab three"))
    cur = json.loads((HOME / "agents" / "m.json").read_text())["targetId"]
    mid = next(t["openerId"] for t in dump("before the close") if t["targetId"] == cur)
    say(f"# close the middle tab {mid} through /json/close: "
        + urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/close/{mid}", timeout=5).read().decode())
    time.sleep(1)
    dump("after the close")
    abx("tabs")
    abx("back")
    abx("tabs")
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"])
    time.sleep(1)
    shutil.rmtree(RUN, ignore_errors=True)
    say("# done")
