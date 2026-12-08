"""#284 reproduction: a "Leave site?" raised by `abx back` (history) and `abx open` in the agent's own window.

    uv run --project <tree>/abx python repro.py <tree>        (the abx of <tree> runs; ports 9335 + 8791)

Throwaway Chrome on 9335 and profile/home in a temp dir; local probe pages only. Each case: open page2.html, open
leaveguard.html, click Arm (user activation), then the command. After it, the harness (not abx) reads the agent tab:
its URL in /json/list, its last committed history entry (Page.getNavigationHistory, browser side) and whether its
renderer answers a 3 s Runtime.evaluate (it does not while Chrome's dialog is up). The tab is then closed."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from websockets.sync.client import connect

TREE = Path(sys.argv[1]).resolve()
CDP, WEB = 9335, 8791
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.mkdtemp(prefix="abx284-"))
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="repro")


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(TREE / "abx"), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time() - t0:.1f}s]\n{p.stdout}{p.stderr}", flush=True)
    return p


def raw(ws_url, method, params=None, timeout=5):
    try:
        with connect(ws_url, max_size=None, open_timeout=5) as c:
            c.send(json.dumps({"id": 1, "method": method, "params": params or {}}))
            while True:
                m = json.loads(c.recv(timeout=timeout))
                if m.get("id") == 1:
                    return m.get("result", m.get("error"))
    except TimeoutError:
        return f"TIMEOUT after {timeout}s"


def agent_tab():
    tid = json.loads((RUN / "home" / "agents" / "repro.json").read_text())["targetId"]
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/list", timeout=5).read())
    return next((t for t in tabs if t["id"] == tid), None)


def look():
    t = agent_tab()
    if not t:
        print("harness: agent tab gone")
        return
    h = raw(t["webSocketDebuggerUrl"], "Page.getNavigationHistory")
    committed = h["entries"][h["currentIndex"]]["url"] if isinstance(h, dict) and "entries" in h else h
    alive = raw(t["webSocketDebuggerUrl"], "Runtime.evaluate", {"expression": "location.href", "returnByValue": True},
                timeout=3)
    print(f"harness: /json/list url={t['url']}\nharness: last committed entry={committed}\n"
          f"harness: renderer answers location.href={alive}\n", flush=True)
    urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/close/{t['id']}", timeout=5).read()
    time.sleep(1)


def case(*cmd):
    print(f"=== case: abx {' '.join(cmd)} after Arm on leaveguard.html", flush=True)
    abx("open", BASE + "/page2.html")
    abx("open", BASE + "/leaveguard.html")
    s = abx("snapshot")
    arm = re.search(r'button "Arm" \[(e\d+)\]', s.stdout)
    abx("click", arm.group(1) if arm else "e0")
    abx(*cmd)
    look()


srv = subprocess.Popen([sys.executable, str(TREE / "stealth-check" / "server.py"), str(TREE / "stealth-check" / "www"),
                        str(RUN / "probe.jsonl"), str(WEB), str(RUN / "headers.jsonl")])
try:
    time.sleep(1)
    print(f"tree={TREE} head={subprocess.run(['git', '-C', str(TREE), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()}")
    case("back")
    case("open", BASE + "/page2.html")
    case("back", "--dialog", "accept")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
