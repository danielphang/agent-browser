"""#228 r1 verifier (r2 copy: ports 9348/8790; texts for keyrafx and clearempty): `abx type` on www/hunt.html, one editor per fresh load (?f=<id>), with a given abx tree.

Usage: python3 hunt.py <abx project dir> <label> <out.jsonl> <f>:<runs>[:clear] ...
abx launches its own throwaway Chrome on CDP port 9346 (profile in a temp folder), www/ served on 127.0.0.1:8795 by
stealth-check/server.py. Per run: open, snapshot, type, then `abx text` reads the page's dump (the editor's text, where
the selection sits, and a log of mouse, key and input events). One JSON line per run; transcript beside the jsonl.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import time

TREE, LABEL, OUT, *PLAN = sys.argv[1:]
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PORT, WEB = 9348, 8790
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"v228-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "v228r2"}
TEXT = {"clear": " new", "keyrafx": "x", "clearempty": ""}
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    with TRANSCRIPT.open("a") as f:
        f.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time() - t0:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    return p


def run(f, i, clear):
    o = abx("open", f"http://127.0.0.1:{WEB}/hunt.html?f={f}&run={i}")
    time.sleep(0.3)
    s = abx("snapshot")
    m = re.search(r'^\s*- textbox "[^"]*".*\[(\w+)\]\s*$', s.stdout, re.M)
    t = abx("type", *(["--clear"] if clear else []), m[1] if m else "e0", TEXT.get(f, " yo"))
    time.sleep(0.4)
    d = re.search(r"DUMP(\{.*?\})PMUD", abx("text", "--max", "500000").stdout, re.S)
    row = {"tree": LABEL, "f": f, "clear": clear, "run": i, "ref": m and m[1], "exits": [o.returncode, s.returncode,
           t.returncode], "type_stdout": t.stdout.strip(), "type_stderr": t.stderr.strip(),
           "dump": json.loads(d[1]) if d else None}
    with open(OUT, "a") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(LABEL, f, i, row["exits"], (t.stdout.strip().splitlines() or [t.stderr.strip()])[0],
          json.dumps(row["dump"] and row["dump"]["text"], ensure_ascii=False), flush=True)


def main():
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(HERE / "www"),
                            str(RUN / "probe.jsonl"), str(WEB)])
    try:
        time.sleep(2)
        for item in PLAN:
            f, n, *flag = item.split(":")
            for i in range(1, int(n) + 1):
                run(f, i, flag == ["clear"])
    finally:
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        subprocess.run(["pkill", "-9", "-f", f"{RUN / 'profile'}"], capture_output=True)


main()
