"""#228 reproduction: `abx type <Chip> " yo"` on www/chip.html (the #170 r2 verifier's Chip field), N fresh loads.

Usage: python3 repro.py <abx project dir> <label> <out.jsonl> [runs] [--headless]
abx launches a throwaway Chrome on CDP port 9343 (profile in a temp folder; with --headless this script starts a
headless one there instead, as the #170 verifiers did), www/ served on 127.0.0.1:8783 by stealth-check/server.py.
Per run: open, snapshot, type, then `abx text` reads the page's dump: the field's text and HTML, its box and the chip's,
and a log of mouse, key and input events, each with where the selection sat. One JSON line per run.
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
RUNS = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4].isdigit() else 10
HEADLESS = "--headless" in sys.argv
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PORT, WEB = 9343, 8783
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"r228-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "r228"}
URL = f"http://127.0.0.1:{WEB}/chip.html"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    with TRANSCRIPT.open("a") as f:
        f.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time() - t0:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    return p


def run(i):
    o = abx("open", f"{URL}?run={i}")
    s = abx("snapshot")
    m = re.search(r'^\s*- textbox "Chip".*\[(e\d+)\]\s*$', s.stdout, re.M)
    t = abx("type", m[1] if m else "e0", " yo")
    time.sleep(0.3)
    d = re.search(r"DUMP(\{.*?\})PMUD", abx("text", "--max", "500000").stdout, re.S)
    row = {"tree": LABEL, "run": i, "exits": [o.returncode, s.returncode, t.returncode],
           "type_stdout": t.stdout.strip(), "type_stderr": t.stderr.strip(), "dump": json.loads(d[1]) if d else None}
    with open(OUT, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(LABEL, i, row["exits"], json.dumps(row["dump"] and row["dump"]["text"], ensure_ascii=False), flush=True)


def main():
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}",
                               "--window-size=1280,1000", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) if HEADLESS else None
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(HERE / "www"),
                            str(RUN / "probe.jsonl"), str(WEB)])
    try:
        time.sleep(2)
        for i in range(1, RUNS + 1):
            run(i)
    finally:
        srv.terminate()
        if chrome:
            chrome.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)


main()
