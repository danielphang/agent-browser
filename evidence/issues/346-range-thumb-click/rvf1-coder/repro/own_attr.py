"""#346 rvf1 (R346-1) in real Chrome: a page's own attributes on the input that match the part abx looks for.
`click` the range <input id="thumb">, then `type 01/15/2028 --clear` into the <input type=date role=spinbutton>,
N fresh loads each, with a given abx. Prints the exit, line 1 and the value before and after.

    uv run --project <abx> python own_attr.py <abx> <stealth-check dir> <www dir> <cdp> <web> <scratch> <N>
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PROJ, SC, WWW = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
CDP, WEB, SCR, N = int(sys.argv[4]), int(sys.argv[5]), Path(sys.argv[6]), int(sys.argv[7])
for d in ("profile", "home"):
    (SCR / d).mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0",
           ABX_AGENT="rvf1own")


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(PROJ), "abx", *a], env=ENV, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def ref(out, role, name):
    m = re.search(rf'^\s*- {role} "{name}"(.*?) \[((?:f\d+)?e\d+)\]', out, re.M)
    return m and (m[1].strip(), m[2])


def first(out, err):
    return (out.splitlines() or err.splitlines() or [""])[0]


srv = subprocess.Popen([sys.executable, str(SC / "server.py"), str(WWW), str(SCR / "probe.jsonl"), str(WEB)])
tally = {"click": [0, 0], "type": [0, 0]}
try:
    time.sleep(1)
    print(f"abx project: {PROJ}")
    for i in range(N):
        abx("open", f"http://127.0.0.1:{WEB}/ownattr.html?tag=click{i}")
        _, s, _ = abx("snapshot")
        before = ref(s, "slider", "Thumb size")
        code, out, err = abx("click", before[1] if before else "e0")
        _, a, _ = abx("snapshot")
        after = (ref(a, "slider", "Thumb size") or [None])[0]
        kept = before is not None and after is not None and after.split(" (")[0] == before[0].split(" (")[0]
        tally["click"][0] += code == 0 and kept
        tally["click"][1] += 1
        print(f"click Thumb size load {i}: before={before and before[0]!r} exit={code} line1={first(out, err)!r} "
              f"after={after!r}", flush=True)
    for i in range(N):
        abx("open", f"http://127.0.0.1:{WEB}/ownattr.html?tag=type{i}")
        _, s, _ = abx("snapshot")
        field = ref(s, "spinbutton", "Tee date")
        code, out, err = abx("type", field[1] if field else "e0", "01/15/2028", "--clear")
        _, t, _ = abx("text")
        value = (re.search(r"Tee date value: (\S+)", t) or [None, None])[1]
        tally["type"][0] += code == 0 and value == "2028-01-15"
        tally["type"][1] += 1
        print(f"type  Tee date   load {i}: ref={field and field[1]!r} exit={code} line1={first(out, err)!r} "
              f"value={value!r}", flush=True)
    print(f"SUMMARY click Thumb size: ok with the value kept in {tally['click'][0]} of {tally['click'][1]}")
    print(f"SUMMARY type Tee date 01/15/2028: ok with value 2028-01-15 in {tally['type'][0]} of {tally['type'][1]}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR / 'profile'}"], capture_output=True)
    srv.terminate()
