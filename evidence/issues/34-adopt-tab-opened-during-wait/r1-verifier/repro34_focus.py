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
try:
    say(f"# project={PROJ}")
    say("\n## S6 adoption by the next command with the user's app frontmost: does it bring Chrome forward?")
    abx("s6", "open", BASE + "/waitpopup.html")
    s = abx("s6", "snapshot")
    abx("s6", "click", ref(s.stdout, "button", "Open during wait"))
    abx("s6", "wait", "--text", "Opener done", "--timeout", "15")
    user = "com.anthropic.claudefordesktop"
    subprocess.run(["osascript", "-e", f'tell application id "{user}" to activate'])
    time.sleep(1.5)
    say(f"    [harness: re-activated {user}; front now={front()}]")
    samples, stop = [], threading.Event()
    def mon():
        while not stop.is_set():
            samples.append(front()); time.sleep(0.05)
    th = threading.Thread(target=mon); th.start()
    n = abx("s6", "snapshot")
    time.sleep(0.5); stop.set(); th.join()
    say(f"    front samples during snapshot (+0.5 s): {len(samples)} distinct={sorted(set(samples))}")
    say("RESULT " + json.dumps({"next_new_tab": "new tab:" in n.stdout, "chrome_front_during": "com.google.Chrome" in samples}))
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    time.sleep(1.5)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
