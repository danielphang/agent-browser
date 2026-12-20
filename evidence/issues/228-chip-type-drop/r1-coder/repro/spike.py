"""#228 spike: on www/chip-spike.html (stealth-check/www/chip.html plus a log of where the selection sits after each
mouseup and at each typed key, read from the document and from the shadow root), `type` into each editor.

Usage: python3 spike.py <abx project dir> <label> <out.jsonl> [runs]
abx launches a throwaway Chrome on CDP port 9343 (temp profile); www/ served on 127.0.0.1:8783. Per run: open,
snapshot, one `type` per editor, snapshot, then `abx text` reads the page's dump. One JSON line per run."""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

TREE, LABEL, OUT = sys.argv[1:4]
RUNS = int(sys.argv[4]) if len(sys.argv) > 4 else 3
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PORT, WEB = 9343, 8783
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"s228-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "s228"}
URL = f"http://127.0.0.1:{WEB}/chip-spike.html"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")
FIELDS = [("Reply", " thanks"), ("Note", " tomorrow"), ("Chip", " yo"), ("Shadow reply", " thanks"),
          ("Shadow note", " tomorrow")]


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
    typed = {}
    for name, text in FIELDS:
        m = re.search(rf'^\s*- textbox "{re.escape(name)}".*\[(e\d+)\]\s*$', s.stdout, re.M)
        t = abx("type", m[1] if m else "e0", text)
        typed[name] = [t.returncode, t.stdout.strip().splitlines()[:1]]
    a = abx("snapshot")
    time.sleep(0.3)
    d = re.search(r"DUMP(\{.*?\})PMUD", abx("text", "--max", "500000").stdout, re.S)
    row = {"tree": LABEL, "run": i, "exits": [o.returncode, s.returncode, a.returncode], "typed": typed,
           "snapshot_before": [ln for ln in s.stdout.splitlines() if "textbox" in ln],
           "snapshot_after": [ln for ln in a.stdout.splitlines() if "textbox" in ln],
           "dump": json.loads(d[1]) if d else None}
    with open(OUT, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(LABEL, i, json.dumps(typed, ensure_ascii=False), json.dumps(row["dump"] and row["dump"]["text"],
                                                                      ensure_ascii=False), flush=True)


srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(HERE / "www"),
                        str(RUN / "probe.jsonl"), str(WEB)])
try:
    time.sleep(1)
    for i in range(1, RUNS + 1):
        run(i)
finally:
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
