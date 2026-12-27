"""r2 verifier (#360): r1 verifier's repro.py plus the fix-wave finding RV1-2 on the page.

r1 verifier (#360): the issue's Done-when, run with one abx tree against stealth-check/www/shortcuts.html.

    python3 repro.py <abx project dir> <www dir> <cdp port> <web port> <scratch dir>

Starts stealth-check/server.py on <web port> serving <www dir>, and a throwaway Chrome through the first `abx open`
(ABX_PORT=<cdp port>, ABX_PROFILE/ABX_HOME under <scratch dir>, ABX_PACE=0). Every abx call goes to transcript.txt in
<scratch dir>; this script prints one JSON object per step. The same www dir (the branch's, which has shortcuts.html) is
served for main and for the branch, so only the abx tree differs."""
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

project, www, cdp, web, scratch = sys.argv[1:6]
scratch = Path(scratch)
(scratch / "profile").mkdir(parents=True, exist_ok=True)
(scratch / "home").mkdir(parents=True, exist_ok=True)
base = f"http://127.0.0.1:{web}"
env = dict(__import__("os").environ, ABX_PORT=cdp, ABX_PROFILE=str(scratch / "profile"), ABX_HOME=str(scratch / "home"),
           ABX_PACE="0", ABX_AGENT="vr")
server_py = Path(__file__).resolve().parents[4] / "stealth-check" / "server.py"
srv = subprocess.Popen([sys.executable, str(server_py), www, str(scratch / "probe.jsonl"), web])


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", project, "abx", *a], env=env, capture_output=True, text=True,
                       timeout=120)
    with (scratch / "transcript.txt").open("a") as f:
        f.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n")
    return p


FIELDS = ("chord", "focus", "search", "palette", "help", "rows", "bold", "italic")


def status():
    m = re.search(r"chord=(\S*) focus=(\S*) search=(\S*) palette=(\S+) help=(\S+) rows=(\S*) bold=(\S*) italic=(\S*) end",
                  abx("text").stdout)
    return dict(zip(FIELDS, m.groups())) if m else {}


def emit(step, **kw):
    print(json.dumps({"step": step, **kw}, ensure_ascii=False), flush=True)


try:
    for _ in range(50):
        try:
            urllib.request.urlopen(base + "/shortcuts.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    o = abx("open", base + "/shortcuts.html?tag=v-keys")
    emit("open", exit=o.returncode)
    for spec in ["k", "?", "/", "Meta+k", "Delete", "Control+Shift+T"]:
        p = abx("press", spec)
        emit("keys", spec=spec, exit=p.returncode, err=p.stderr.strip()[-120:], chord=status().get("chord", "").split(","))
    for tag, spec in [("slash", "/"), ("help", "?"), ("palette", "Meta+k"), ("delete", "Delete")]:
        abx("open", f"{base}/shortcuts.html?tag=v-{tag}")
        before = status()
        p = abx("press", spec)
        after = status()
        snap = abx("snapshot").stdout if spec == "Meta+k" else ""
        emit("journey", spec=spec, exit=p.returncode, err=p.stderr.strip()[-120:], focus_before=before.get("focus"),
             after={k: after.get(k) for k in ("focus", "search", "palette", "help", "rows")},
             palette_dialog_in_snapshot=bool(re.search(r'^\s*- dialog "Command palette"', snap, re.M)))
    abx("open", base + "/shortcuts.html?tag=v-refused")
    for spec in ["Meta+T", "Meta+W", "Meta+L", "Meta+N", "Meta+Q", "Meta+R", "Meta+Shift+T", "Meta+,", "Meta+t",
                 "Shift+Meta+T", "Foo"]:
        p = abx("press", spec)
        emit("refused", spec=spec, exit=p.returncode, err=(p.stderr.strip().splitlines() or [""])[-1][-110:],
             page_chord_after=status().get("chord"))
    # RV1-2 (fix wave 1): a modifier on a character no key types is refused, and the page sees no keydown;
    # a lone such character still goes out as `type` sends it.
    abx("open", base + "/shortcuts.html?tag=v-nokey")
    for spec in ["Meta+\u6f22", "Shift+\u6f22", "Control+\U0001f600", "Alt+\xa0", "Meta+k", "\u6f22"]:
        p = abx("press", spec)
        emit("nokey", spec=spec, exit=p.returncode, err=(p.stderr.strip().splitlines() or [""])[-1][-110:],
             page_chord_after=status().get("chord"))
    # Meta+b and Meta+i in the fixture's editor (the page's own handler bolds and italicises the selection)
    abx("open", base + "/shortcuts.html?tag=v-editor")
    s = abx("snapshot").stdout
    m = re.search(r'- textbox "Editor"[^\[\n]*\[(e\d+)\]', s)
    t = abx("type", m.group(1) if m else "e0", "hello")
    ex = [abx("press", k).returncode for k in ("Meta+Shift+ArrowLeft", "Meta+b", "Meta+i")]
    st = status()
    emit("editor", type_exit=t.returncode, press_exits=ex, bold=st.get("bold"), italic=st.get("italic"))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
