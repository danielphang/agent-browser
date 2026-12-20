"""Measure what Chrome itself does with Cmd chords sent as raw CDP Input.dispatchKeyEvent (the way abx sends keys),
and whether `abx press Delete` deletes forward in a text field. Throwaway Chrome launched by abx on CDP 9351, local
fixture server on 8881; no real site, no real profile.

    uv run --project abx python chord_reach.py <worktree>

Per chord: the page targets before and after (a new tab or window would add one, a closed tab would drop one), the
page's own record of the chord (shortcuts.html status line) and whether Chrome is still up."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from websockets.sync.client import connect

root = Path(sys.argv[1]).resolve()
CDP, WEB = 9351, 8881
base = Path(tempfile.mkdtemp(prefix="abx-chord-reach-"))
env = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(base / "profile"), ABX_HOME=str(base / "home"),
           ABX_PACE="0", ABX_AGENT="m")
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
MODS = {"Meta": ("MetaLeft", 91, 4), "Shift": ("ShiftLeft", 16, 8)}


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(root / "abx"), "abx", *a], env=env, capture_output=True,
                       text=True, cwd=root)
    print(f"$ abx {' '.join(a)}  [exit {p.returncode}]\n{p.stdout.strip()}\n{p.stderr.strip()}".rstrip(), flush=True)
    return p


def pages():
    try:
        return [(t["id"], t["url"]) for t in json.loads(DIRECT.open(f"http://127.0.0.1:{CDP}/json/list", timeout=3).read())
                if t["type"] == "page"]
    except OSError as e:
        return f"CDP down: {e}"


def chord(ws_url, mods, key, code, kc):
    events, bits = [], 0
    for m in mods:
        mc, mk, b = MODS[m]
        bits |= b
        events.append({"type": "rawKeyDown", "key": m, "code": mc, "windowsVirtualKeyCode": mk, "modifiers": bits,
                       "location": 1})
    events += [{"type": "rawKeyDown", "key": key, "code": code, "windowsVirtualKeyCode": kc, "modifiers": bits},
               {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": kc, "modifiers": bits}]
    for m in reversed(mods):
        mc, mk, b = MODS[m]
        bits &= ~b
        events.append({"type": "keyUp", "key": m, "code": mc, "windowsVirtualKeyCode": mk, "modifiers": bits,
                       "location": 1})
    with connect(ws_url, max_size=None) as c:
        for i, e in enumerate(events, 1):
            c.send(json.dumps({"id": i, "method": "Input.dispatchKeyEvent", "params": e}))
            r = json.loads(c.recv(timeout=5))
            if "error" in r:
                print(f"  CDP error on {e['type']} {e['key']}: {r['error']}")
            time.sleep(0.08)


srv = subprocess.Popen([sys.executable, str(root / "stealth-check" / "server.py"), str(root / "stealth-check" / "www"),
                        str(base / "probe.jsonl"), str(WEB), str(base / "headers.jsonl")])
try:
    time.sleep(1)
    print("== 1. Delete in a text field: type `abc` into the search box, ArrowLeft twice, Delete")
    abx("open", f"http://127.0.0.1:{WEB}/shortcuts.html?tag=m-delete")
    snap = abx("snapshot").stdout
    ref = next(l.split("[")[-1].rstrip("]") for l in snap.splitlines() if l.lstrip().startswith('- searchbox "Search"'))
    abx("type", ref, "abc")
    abx("press", "ArrowLeft")
    abx("press", "ArrowLeft")
    abx("press", "Delete")
    abx("text")
    print("== 2. Cmd chords as raw Input.dispatchKeyEvent to the page target (abx's refusal bypassed)")
    for mods, key, code, kc, what in [(["Meta"], "t", "KeyT", 84, "new tab"), (["Meta"], "n", "KeyN", 78, "new window"),
                                      (["Meta"], "r", "KeyR", 82, "reload"),
                                      (["Meta", "Shift"], "T", "KeyT", 84, "reopen closed tab"),
                                      (["Meta"], "1", "Digit1", 49, "first tab"),
                                      (["Meta", "Shift"], "W", "KeyW", 87, "close window"),
                                      (["Meta"], "w", "KeyW", 87, "close tab")]:
        abx("open", f"http://127.0.0.1:{WEB}/shortcuts.html?tag=m-{code}")
        before = pages()
        ws = json.loads(DIRECT.open(f"http://127.0.0.1:{CDP}/json/list", timeout=3).read())
        ws = next(t["webSocketDebuggerUrl"] for t in ws if t["type"] == "page" and f"m-{code}" in t["url"])
        print(f"-- {'+'.join(mods)}+{key} ({what}); pages before: {before}")
        chord(ws, mods, key, code, kc)
        time.sleep(2)
        print(f"   pages after 2 s: {pages()}")
        t = abx("text").stdout
        print(f"   page status: {next((l for l in t.splitlines() if l.startswith('chord=')), None)}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
