"""r1 verifier for #170: drive the real abx CLI of one tree (main or branch) against www/edges.html.

Usage: python3 verify.py <abx project dir> <label> <out.jsonl>
Throwaway headless Chrome on 9347 (temp profile, ABX_PROFILE points at it so abx can never fall back to
~/.agent-chrome), www/ served on 127.0.0.1:8787 by stealth-check/server.py. Three runs, a fresh page each.
Per run: every field gets one `type` (no --clear) except Blank (`hello` then ` world`), Wipe (`--clear`), and Long
(SKILL.md's recipe: type, press Enter, type). Then `abx text` reads the page's own dump of every value and its log
of every key/mouse event (key, code, metaKey, isTrusted, timeStamp). One JSON line per run.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

TREE, LABEL, OUT = sys.argv[1:4]
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PORT, WEB = 9347, 8787
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"v170-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "v170"}
URL = f"http://127.0.0.1:{WEB}/edges.html"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")

# (accessible name, page id, text typed without --clear)
APPEND = [("Golf", "golf", " near me"), ("Tee", "tee", " course"), ("Hebrew", "rtl", " abc"),
          ("Picky", "picky", " xyz"), ("Mail", "mail", ".uk"), ("Site", "site", "/more"), ("Phone", "phone", "89"),
          ("Secret", "secret", "!!"), ("Find", "find", " today"), ("Rich", "rich", " five"), ("Chip", "chip", " yo"),
          ("Shade", "shade", " more"), ("Day Day", "day", "9")]


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    with TRANSCRIPT.open("a") as f:
        f.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time() - t0:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    return p


def ref(snap, name):
    m = re.search(rf'^\s*- (?!StaticText)\S+ "{re.escape(name)}".*\[(e\d+)\]\s*$', snap, re.M)
    return m[1] if m else "e0"


def run(i):
    exits = {"open": abx("open", URL).returncode}
    s = abx("snapshot").stdout
    for name, _, text in APPEND:
        exits[name] = abx("type", ref(s, name), text).returncode
    exits["Blank"] = [abx("type", ref(s, "Blank"), t).returncode for t in ("hello", " world")]
    exits["Wipe"] = abx("type", ref(s, "Wipe"), "x", "--clear").returncode
    exits["Long"] = [abx("type", ref(s, "Long"), " END").returncode, abx("press", "Enter").returncode,
                     abx("type", ref(s, "Long"), "line 31").returncode]
    time.sleep(0.3)
    t = abx("text", "--max", "500000").stdout
    dump = re.search(r"DUMP(\{.*?\})PMUD", t, re.S)
    evlog = re.search(r"EVLOG(\[.*?\])GOLVE", t, re.S)
    row = {"tree": LABEL, "run": i, "exits": exits, "values": json.loads(dump[1]) if dump else None,
           "events": json.loads(evlog[1]) if evlog else None}
    with open(OUT, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(LABEL, i, json.dumps(row["values"], ensure_ascii=False), flush=True)


def main():
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}",
                               "--window-size=1280,1000", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(HERE / "www"),
                            str(RUN / "probe.jsonl"), str(WEB)])
    try:
        time.sleep(0.5)
        for i in range(1, 4):
            run(i)
    finally:
        srv.terminate()
        chrome.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)


main()
