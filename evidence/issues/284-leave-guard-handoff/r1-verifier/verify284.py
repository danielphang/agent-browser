"""#284 verifier reproduction, the same script for main and the branch.

    uv run --project <tree>/abx python verify284.py <tree> <www>

<www> = a copy of <tree>/stealth-check/www plus guardform.html. Throwaway Chrome on 9335 (profile/home in a temp dir),
probe server on 8791, local pages only. Each case runs as its own agent (own window), and after each abx command that
may leave a page the HARNESS (not abx) reads the agent tab over a separate raw CDP connection: location.href, the
first input's value (what the user typed), and whether the renderer answers within 3 s (it does not while a dialog is
up). The case's window is closed at the end."""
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

TREE, WWW = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
CDP, WEB = 9335, 8791
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.mkdtemp(prefix="v284-"))
AGENT = "x"


def env():
    return dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"),
                ABX_PACE="0", ABX_AGENT=AGENT)


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "-q", "--project", str(TREE / "abx"), "abx", *a], env=env(), capture_output=True,
                       text=True, timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time() - t0:.1f}s]\n{p.stdout}{p.stderr}", flush=True)
    return p


def ref(out, role, name):
    m = re.search(rf'{role} "{re.escape(name)}"[^\[]*\[(e\d+)\]', out)
    return m.group(1) if m else "e0"


def tab():
    tid = json.loads((RUN / "home" / "agents" / f"{AGENT}.json").read_text())["targetId"]
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/list", timeout=5).read())
    return next((t for t in tabs if t["id"] == tid), None)


def look(label):
    t = tab()
    if not t:
        print(f"harness[{label}]: agent tab gone\n", flush=True)
        return
    expr = ("JSON.stringify([location.href, (document.querySelector('input')||{}).value, "
            "(document.getElementById('log')||{}).textContent])")
    try:
        with connect(t["webSocketDebuggerUrl"], max_size=None, open_timeout=5) as c:
            c.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {"expression": expr,
                                                                                "returnByValue": True}}))
            while True:
                m = json.loads(c.recv(timeout=3))
                if m.get("id") == 1:
                    seen = m["result"]["result"]["value"]
                    break
    except TimeoutError:
        seen = "RENDERER DID NOT ANSWER in 3 s (dialog up?)"
    print(f"harness[{label}]: /json/list url={t['url']}  page [href, first input value, #log]={seen}\n", flush=True)


def close_case():
    if t := tab():
        urllib.request.urlopen(f"http://127.0.0.1:{CDP}/json/close/{t['id']}", timeout=5).read()
    time.sleep(1)


def case(name):
    global AGENT
    AGENT = name
    print(f"\n======== case {name}", flush=True)


srv = subprocess.Popen([sys.executable, str(TREE / "stealth-check" / "server.py"), str(WWW), str(RUN / "probe.jsonl"),
                        str(WEB), str(RUN / "headers.jsonl")])
try:
    time.sleep(1)
    sha = (TREE / ".sha").read_text().strip() if (TREE / ".sha").exists() else subprocess.run(
        ["git", "-C", str(TREE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    print(f"tree={TREE} head={sha}")

    case("donewhen")  # the issue's Done-when, plus --dialog accept afterwards
    abx("open", BASE + "/page2.html")
    abx("open", BASE + "/leaveguard.html")
    abx("click", ref(abx("snapshot").stdout, "button", "Arm"))
    abx("back"); look("after back")
    abx("open", BASE + "/page2.html"); look("after open page2")
    abx("back", "--dialog", "accept"); look("after back --dialog accept")
    close_case()

    case("typed")  # user activation by typing, as on a real booking form; is the typed text kept?
    abx("open", BASE + "/page2.html")
    abx("open", BASE + "/leaveguard.html")
    abx("type", ref(abx("snapshot").stdout, "textbox", "Draft"), "booking notes 42")
    abx("back"); look("after back")
    abx("open", BASE + "/page2.html"); look("after open page2")
    close_case()

    case("linkkey")  # an Enter that submits and a click on a link, on a guarded page
    abx("open", BASE + "/guardform.html")
    abx("type", ref(abx("snapshot").stdout, "textbox", "Notes"), "draft")
    abx("press", "Enter"); look("after press Enter (focus in the field: submits)")
    abx("click", ref(abx("snapshot").stdout, "link", "Go to page two")); look("after click link")
    close_case()

    case("noguard")  # control: back with no guard must still be ok
    abx("open", BASE + "/page2.html")
    abx("open", BASE + "/index.html?tag=v284")
    abx("back"); look("after back")
    close_case()

    case("confirm")  # control: a dismissed confirm keeps exit 0 and its accept hint
    abx("open", BASE + "/jsdialog.html")
    abx("click", ref(abx("snapshot").stdout, "button", "Confirm"))
    close_case()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
