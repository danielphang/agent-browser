"""#169 rf1 coder: V1 reproduction. Home/End and the Meta chords SKILL.md points to, in a focused field, real CLI.

Usage: python3 repro_home_end.py <abx project dir> <label> <out.jsonl>
Same harness as r1-verifier/cli_regress.py (throwaway headless Chrome, abx via ABX_PORT, ABX_PACE=0,
r1-verifier/www/vkeys.html served by stealth-check/server.py), on ports 9347/8789 so it cannot meet another lane.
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
WWW = HERE.parent / "r1-verifier" / "www"
PORT, WEB = 9347, 8789
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"rf1-169-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_HOME": str(RUN / "home"), "ABX_PACE": "0", "ABX_AGENT": "rf1"}
BASE = f"http://127.0.0.1:{WEB}/vkeys.html"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")

SCENARIOS = [
    ("textarea-caret-3", "?f=ta&c=3", False,
     ["End", "Shift+End", "Meta+ArrowRight", "Shift+Meta+ArrowRight", "Meta+ArrowDown"]),
    ("textarea-caret-end", "?f=ta", False, ["Home", "Shift+Home", "Meta+ArrowLeft", "Shift+Meta+ArrowLeft",
                                             "Meta+ArrowUp"]),
    ("textarea-caret-end-page-scrolled", "?f=ta", True, ["Home", "Shift+Home", "Meta+ArrowLeft"]),
    ("input-caret-3", "?f=in&c=3", False, ["End", "Meta+ArrowRight"]),
]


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


def status():
    m = re.search(r"ST(\{.*?\})TS", abx("text").stdout)
    return json.loads(m[1]) if m else None


def main():
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}",
                               "--window-size=1280,800", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(RUN / "probe.jsonl"),
                            str(WEB)])
    try:
        time.sleep(0.5)
        for name, query, scroll, keys in SCENARIOS:
            for key in keys:
                o = abx("open", BASE + query)
                sc = abx("scroll", "down", "2000").returncode if scroll else None
                time.sleep(0.8)
                before = status()
                p = abx("press", key)
                time.sleep(1.2)
                after = status()
                row = {"tree": LABEL, "scenario": name, "key": key, "open": o.returncode, "scroll": sc,
                       "press": p.returncode, "press_out": p.stdout.split("\n")[0],
                       "y": [before and before["y"], after and after["y"]],
                       "ta": [before and before["ta"][:2], after and after["ta"][:2]],
                       "in": [before and before["in"][:2], after and after["in"][:2]]}
                print(json.dumps(row), flush=True)
                with open(OUT, "a") as f:
                    f.write(json.dumps(row) + "\n")
    finally:
        chrome.terminate()
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)


main()
