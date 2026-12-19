"""#289 end to end: the real abx CLI of the tree given as argv[1] (its abx/ project) against a throwaway headless Chrome
on port 9556 (profile in a temp dir, pointed at by ABX_PORT alone) and stealth-check/www of this worktree served on
127.0.0.1:8899. Pacing is off for 127.0.0.1. The harness crashes the agent tab's renderer with CDP Page.crash (test
code, not abx). Never touches 9222 or any real profile.

S1 open page2 · crash · S2 snapshot · S3 open index · S4 snapshot   (the crash)
Agent i289d, its own window: S5 open latealert (it alerts 4 s after loading) · S6 wait --text (the alert comes while
it reads) · S7 open page2?tag=pastalert   (a dialog, not a crash)"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.request

from websockets.sync.client import connect

TREE = pathlib.Path(sys.argv[1])
ROOT = pathlib.Path(__file__).resolve().parents[5]
PORT, WEB = 9556, 8899
BASE = f"http://127.0.0.1:{WEB}"
RUN = pathlib.Path(tempfile.mkdtemp(prefix="i289-e2e-"))
HOME = RUN / "home"
HDRLOG = RUN / "headers.jsonl"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {
    "ABX_PORT": str(PORT), "ABX_HOME": str(HOME), "ABX_AGENT": "i289"}


def abx(*a, agent="i289"):
    t = time.time()
    p = subprocess.run(["uv", "run", "--project", str(TREE / "abx"), "abx", *a], env=ENV | {"ABX_AGENT": agent},
                       capture_output=True, text=True, timeout=300)
    print(f"[{agent}] $ abx {' '.join(a)}   [exit {p.returncode}, {time.time() - t:.1f}s]")
    for line in p.stdout.strip().splitlines()[:4]:
        print("   out:", line)
    return p


def tab(agent="i289"):
    tid = json.loads((HOME / "agents" / f"{agent}.json").read_text())["targetId"]
    info = next(t for t in json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())
                if t["id"] == tid)
    return tid, info


def requested(path):
    return any(json.loads(line)["path"] == path for line in HDRLOG.read_text().splitlines())


srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                        str(RUN / "probe.jsonl"), str(WEB), str(HDRLOG)])
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}", "--no-first-run",
                           "--no-default-browser-check", "about:blank"], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL)
try:
    for _ in range(100):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1)
            urllib.request.urlopen(BASE + "/latealert.html", timeout=1)
            break
        except OSError:
            time.sleep(0.2)
    HDRLOG.write_text("")
    print(f"tree={TREE} chrome port={PORT} www={ROOT / 'stealth-check' / 'www'}")
    abx("open", BASE + "/page2.html?tag=before")
    tid, info = tab()
    with connect(f"ws://127.0.0.1:{PORT}/devtools/page/{tid}", max_size=None) as c:
        c.send(json.dumps({"id": 1, "method": "Page.crash"}))
        time.sleep(1.0)
    print(f"-- (harness) Page.crash sent to the agent tab {tid} on {info['url']}")
    abx("snapshot")
    abx("open", BASE + "/index.html?tag=after")
    abx("snapshot")
    print(f"-- server got /index.html?tag=after: {requested('/index.html?tag=after')}; tab now {tab()[1]['url']}")
    abx("open", BASE + "/latealert.html", agent="i289d")
    abx("wait", "--text", "never on this page", "--timeout", "8", agent="i289d")
    print(f"-- after the wait: title={tab('i289d')[1]['title']!r}")
    abx("open", BASE + "/page2.html?tag=pastalert", agent="i289d")
    _, info = tab("i289d")
    print(f"-- tab after: url={info['url']} title={info['title']!r} (title stays 'Late alert' while the alert is up); "
          f"server got /page2.html?tag=pastalert: {requested('/page2.html?tag=pastalert')}")
    rows = [json.loads(line) for f in HOME.glob("runs/*/actions.jsonl") for line in f.read_text().splitlines()]
    print("-- actions.jsonl:", [(r["command"], r["result"][:40], r["duration_s"]) for r in rows])
finally:
    chrome.terminate()
    srv.terminate()
    time.sleep(1)
    chrome.kill()
