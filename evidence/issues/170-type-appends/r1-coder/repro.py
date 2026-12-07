"""#170 repro: `abx type` through the real CLI, once per abx tree (main, branch), on local pages.

Usage: python3 repro.py <abx project dir> <label> <www dir> <out.jsonl>
Starts a throwaway headless Chrome on 9343 (profile in a temp dir) and points abx at it (ABX_PORT only, ABX_PACE=0);
serves <www dir> on 127.0.0.1:8783 with stealth-check/server.py; kills both at the end. <www dir> holds the tree's
fields.html and this folder's www/cleartime.html. One JSON line per scenario.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

TREE, LABEL, WWW, OUT = sys.argv[1:5]
ROOT = pathlib.Path(__file__).resolve().parents[4]
PORT, WEB = 9343, 8783
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"r170-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_HOME": str(RUN / "home"), "ABX_PACE": "0", "ABX_AGENT": "r170"}
BASE = f"http://127.0.0.1:{WEB}"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")


def abx(*a):
    t0 = time.time()
    try:
        p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                           timeout=120, cwd=ROOT)
    except subprocess.TimeoutExpired:
        p = subprocess.CompletedProcess(a, -9, "", "TIMEOUT after 120 s")
    with TRANSCRIPT.open("a") as f:
        f.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time() - t0:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    return p


def ref(snap, name):
    m = re.search(rf'- (?:textbox|spinbutton|combobox) "{name}".*?\[(e\d+)\]', snap)
    return m[1] if m else "e0"


def value(snap, name):
    m = re.search(rf'- (?:textbox|spinbutton|combobox) "{name}"(?: = "(.*?)")?[ \[(]', snap)
    return m[1] if m else None


def emit(row):
    row = {"tree": LABEL, **row}
    print(json.dumps(row), flush=True)
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")


def append_run(i):
    """The issue's Done-when, one run: each prefilled field gets one `type` without --clear."""
    o = abx("open", f"{BASE}/fields.html")
    s = abx("snapshot").stdout
    exits = {name: abx("type", ref(s, name), text).returncode
             for name, text in (("Search box", " near me"), ("Reply", " today"), ("Message", " again"),
                                ("Count", "0"), ("City", " CA"))}
    after = abx("snapshot").stdout
    emit({"scenario": "append", "run": i, "open": o.returncode, "type_exits": exits,
          "values": {n: value(after, n) for n in ("Search box", "Reply", "Message", "Count", "City")}})


def twice_run():
    abx("open", f"{BASE}/fields.html")
    s = abx("snapshot").stdout
    e = [abx("type", ref(s, "Empty box"), t).returncode for t in ("hello", " world")]
    emit({"scenario": "type twice into the empty box", "type_exits": e,
          "value": value(abx("snapshot").stdout, "Empty box")})


def newline_run(i):
    """SKILL.md's multi-line recipe: type, press Enter, type."""
    abx("open", f"{BASE}/fields.html")
    s = abx("snapshot").stdout
    e = [abx("type", ref(s, "Notes"), " end").returncode, abx("press", "Enter").returncode,
         abx("type", ref(s, "Notes"), "line four").returncode]
    emit({"scenario": "newline recipe in Notes (line one / line two)", "run": i, "exits": e,
          "value": value(abx("snapshot").stdout, "Notes")})


def clear_timing():
    """Page-measured key times of `type --clear`: each key's down->up and the gaps between consecutive events."""
    abx("open", f"{BASE}/cleartime.html")
    s = abx("snapshot").stdout
    t = abx("type", ref(s, "Box"), "x", "--clear")
    ev = re.search(r"EV\[(.*?)\]VE", abx("text").stdout)
    ev = [(k, c, float(ms)) for k, c, ms in (x.split(":") for x in ev[1].split(",") if x)] if ev else []
    clear = ev[:6]
    downs, holds = {}, {}
    for kind, code, ms in clear:
        if kind == "keydown":
            downs[code] = ms
        elif code in downs:
            holds[code] = round(ms - downs.pop(code), 1)
    emit({"scenario": "type --clear key timing (page-measured)", "type": t.returncode,
          "clear_events": [f"{k}:{c}" for k, c, _ in clear], "holds_ms": holds,
          "gaps_ms": [round(b[2] - a[2], 1) for a, b in zip(clear, clear[1:])],
          "value": value(abx("snapshot").stdout, "Box")})


def main():
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}",
                               "--window-size=1280,800", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), WWW, str(RUN / "probe.jsonl"),
                            str(WEB)])
    try:
        time.sleep(0.5)
        for i in range(1, 4):
            append_run(i)
        twice_run()
        for i in range(1, 4):
            newline_run(i)
        clear_timing()
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)


main()
