#!/usr/bin/env python3
"""Verifier repro for #34, run once against main's abx and once against the branch's abx (same pages, same steps).

usage: python3 repro34.py <abx project dir> <www dir> <out file> <scratch run dir>
Throwaway Chrome on 9335 (launched by the first abx command), throwaway profile, local http.server on 8781.
Never touches 9222 / ~/.agent-chrome. The harness's own CDP use (S4: an orphan tab with no opener, as a user or
another program would open) is test scaffolding, not abx.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

PROJ, WWW, OUT, RUN = sys.argv[1:5]
PORT, WEB = 9335, 8781
BASE = f"http://127.0.0.1:{WEB}"
shutil.rmtree(RUN, ignore_errors=True)
PROFILE, HOME = f"{RUN}/profile", f"{RUN}/home"
os.makedirs(PROFILE), os.makedirs(HOME)
REF = re.compile(r'^\s*- (\S+) "(.*)" \[(e\d+)\]')
log = open(OUT, "w")


def say(s):
    print(s, flush=True)
    log.write(s + "\n")
    log.flush()


def front():
    asn = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()
    b = subprocess.run(["lsappinfo", "info", "-only", "bundleid", asn], capture_output=True, text=True).stdout
    m = re.search(r'bundleID="([^"]+)"', b)
    return m.group(1) if m else b.strip()


def abx(agent, *argv):
    env = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=PROFILE, ABX_HOME=HOME, ABX_PACE="0", ABX_AGENT=agent)
    f0, t0 = front(), time.time()
    p = subprocess.run(["uv", "run", "-q", "--project", PROJ, "abx", *argv], env=env, capture_output=True, text=True)
    say(f"$ ABX_AGENT={agent} abx {' '.join(argv)}   [exit={p.returncode} {time.time() - t0:.1f}s front before={f0} "
        f"after={front()}]")
    for line in (p.stdout + p.stderr).strip().splitlines()[:6]:
        say("    " + line)
    return p


def ref(out, role, name):
    for line in out.splitlines():
        m = REF.match(line)
        if m and m.group(1) == role and m.group(2) == name:
            return m.group(3)
    return "e0"


def seen(agent):
    with open(f"{HOME}/agents/{agent}.json") as f:
        s = json.load(f)
    return f"targetId={s.get('targetId')} seen={s.get('seen')}"


def pages():
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list") as r:
        return [(t["id"][:8], t["url"]) for t in json.load(r) if t["type"] == "page"]


def orphan_tab(delay):
    """Like a user or another program opening a tab: no openerId."""
    def go():
        time.sleep(delay)
        code = ("import asyncio,json,urllib.request\nfrom abx.cdp import CDP\n"
                f"ws=json.load(urllib.request.urlopen('http://127.0.0.1:{PORT}/json/version'))['webSocketDebuggerUrl']\n"
                "async def m():\n c=await CDP.connect(ws)\n"
                f" print(await c.send('Target.createTarget',{{'url':'{BASE}/plain.html?orphan=1'}}))\n await c.close()\n"
                "asyncio.run(m())")
        p = subprocess.run(["uv", "run", "-q", "--project", PROJ, "python", "-c", code], capture_output=True, text=True)
        say(f"    [harness: orphan tab created at +{delay}s: {p.stdout.strip() or p.stderr.strip()[-200:]}]")
    t = threading.Thread(target=go)
    t.start()
    return t


srv = subprocess.Popen([sys.executable, "-m", "http.server", str(WEB), "--bind", "127.0.0.1", "--directory", WWW],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1)
result = {}
try:
    say(f"# project={PROJ}")
    # S1 issue proof: popup opens 4 s after the click, i.e. during `wait --text`
    say("\n## S1 popup during `wait --text` (issue proof)")
    abx("s1", "open", BASE + "/waitpopup.html")
    s = abx("s1", "snapshot")
    abx("s1", "click", ref(s.stdout, "button", "Open during wait"))
    w = abx("s1", "wait", "--text", "Opener done", "--timeout", "15")
    say("    state after wait: " + seen("s1"))
    n = abx("s1", "snapshot")
    n2 = abx("s1", "text")
    result["S1"] = {"wait_new_tab": "new tab:" in w.stdout, "next_new_tab": "new tab:" in n.stdout,
                    "next_on_popup": "popup=1" in n.stdout, "after_new_tab_again": "new tab:" in n2.stdout}

    # S2 wait that times out (error path) while the page opens a tab
    say("\n## S2 popup during a `wait --text` that times out")
    abx("s2", "open", BASE + "/waitpopup.html")
    s = abx("s2", "snapshot")
    abx("s2", "click", ref(s.stdout, "button", "Open during wait"))
    w = abx("s2", "wait", "--text", "never appears", "--timeout", "6")
    n = abx("s2", "snapshot")
    result["S2"] = {"wait_exit": w.returncode, "next_new_tab": "new tab:" in n.stdout}

    # S3 two popups during wait
    say("\n## S3 two popups during `wait --text`")
    abx("s3", "open", BASE + "/two.html")
    s = abx("s3", "snapshot")
    abx("s3", "click", ref(s.stdout, "button", "Open two"))
    abx("s3", "wait", "--text", "Two done", "--timeout", "15")
    n = abx("s3", "snapshot")
    n2 = abx("s3", "snapshot")
    say("    pages: " + json.dumps(pages()))
    result["S3"] = {"next_new_tab": "new tab:" in n.stdout, "second_new_tab": "new tab:" in n2.stdout}

    # S4 orphan tab (no opener) appears during wait: never adopted
    say("\n## S4 orphan tab (no openerId) during `wait --text`")
    abx("s4", "open", BASE + "/plain.html")
    s = abx("s4", "snapshot")
    abx("s4", "click", ref(s.stdout, "button", "Start"))
    t = orphan_tab(1.5)
    abx("s4", "wait", "--text", "Plain done", "--timeout", "15")
    t.join()
    n = abx("s4", "snapshot")
    result["S4"] = {"next_new_tab": "new tab:" in n.stdout, "still_plain": "plain.html " in n.stdout or
                    "plain.html ·" in n.stdout}

    # S5 another agent opens its own window while agent s5a waits: neither adopts the other's tab
    say("\n## S5 other agent's window opened during `wait --text`")
    abx("s5a", "open", BASE + "/plain.html?agent=a")
    s = abx("s5a", "snapshot")
    abx("s5a", "click", ref(s.stdout, "button", "Start"))
    th = threading.Thread(target=lambda: (time.sleep(1.0), abx("s5b", "open", BASE + "/plain.html?agent=b")))
    th.start()
    abx("s5a", "wait", "--text", "Plain done", "--timeout", "15")
    th.join()
    na = abx("s5a", "snapshot")
    nb = abx("s5b", "snapshot")
    result["S5"] = {"a_new_tab": "new tab:" in na.stdout, "b_new_tab": "new tab:" in nb.stdout,
                    "a_on_a": "agent=a" in na.stdout, "b_on_b": "agent=b" in nb.stdout}
    say("\nRESULT " + json.dumps(result))
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    time.sleep(1.5)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
