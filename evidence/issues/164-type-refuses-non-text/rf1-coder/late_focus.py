#!/usr/bin/env python3
"""rf1 coder repro for #164 V1: `abx type <icon> cats` on each case of late-focus.html (next to this file), with one abx
checkout, `rounds` times. Adapted from r1-verifier/hunt164late.py.

usage: late_focus.py <abx project dir> <stealth-check/server.py> <out file> <label> <rounds>
Throwaway Chrome on 9335 (fresh profile), web server on 127.0.0.1:8779 serving a temp copy of the page. Each case
reloads the page. Per case: the abx type command verbatim (argv, exit, wall time, stdout, stderr), the page's LOG line
(clicks by target id, keydowns by focused id) and the field's snapshot line. A tally per case closes the file:
full = exit 0 and the field holds 'cats'; partial = exit 0 and it does not (ok printed, keys lost);
refused = exit 1 `nothing typed`."""
import os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from collections import Counter
from pathlib import Path

ABX, SERVER, OUT, LABEL, ROUNDS = sys.argv[1:6]
PORT = 8779
RUN = Path(tempfile.mkdtemp(prefix="late164-", dir=os.environ.get("TMPDIR")))
PROFILE, HOME, WWW = RUN / "profile", RUN / "home", RUN / "www"
for d in (PROFILE, HOME, WWW):
    d.mkdir()
shutil.copy(Path(__file__).with_name("late-focus.html"), WWW / "late-focus.html")
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT="v164")
URL = f"http://127.0.0.1:{PORT}/late-focus.html"
out = open(OUT, "w")

CASES = [  # (case, icon name, field name)
    ("focus in setTimeout 0", "Icon timeout 0", "Field 0"),
    ("focus in requestAnimationFrame", "Icon raf", "Field raf"),
    ("focus in setTimeout 30", "Icon timeout 30", "Field 30"),
    ("focus in setTimeout 150", "Icon timeout 150", "Field 150"),
    ("focus on mouseup + setTimeout 0", "Icon mouseup", "Field mouseup"),
    ("focusable icon, field focus in setTimeout 30", "Tab icon timeout 30", "Field tab 30"),
    ("focusable icon, field focus in setTimeout 150", "Tab icon timeout 150", "Field tab 150"),
    ("icon that focuses nothing", "Dead icon", "Field dead"),
]


def w(s=""):
    out.write(s + "\n"); out.flush()


def abx(*a, log=True):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=ENV, capture_output=True, text=True, timeout=120)
    if log:
        w(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time()-t0:.2f}s]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}")
    return p


def line(snap, name):
    return next((ln.strip() for ln in snap.splitlines() if f'"{name}"' in ln), None)


tally = {c[0]: Counter() for c in CASES}
srv = subprocess.Popen([sys.executable, SERVER, str(WWW), str(RUN / "probe.jsonl"), str(PORT)])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(URL, timeout=0.5); break
        except OSError:
            time.sleep(0.1)
    w(f"# {LABEL}: abx project {ABX}; page {URL}; {ROUNDS} rounds; run dir {RUN}")
    for rnd in range(int(ROUNDS)):
        for case, icon, field in CASES:
            w(f"\n===== round {rnd + 1} CASE: {case}")
            abx("open", URL, log=False)
            snap = abx("snapshot", log=False).stdout
            before = line(snap, icon)
            w(f"snapshot line before: {before!r}")
            r = abx("type", (re.findall(r"\[(\w+)\]", before or "") or ["e0"])[-1], "cats")
            time.sleep(1.0)
            txt = abx("text", log=False).stdout
            w("page " + next((l.strip() for l in txt.splitlines() if l.strip().startswith("LOG:")), "LOG line not found"))
            after = line(abx("snapshot", log=False).stdout, field)
            w(f"snapshot after [{field}]: {after!r}")
            full = bool(after) and '= "cats"' in after
            tally[case]["full" if r.returncode == 0 and full else "partial" if r.returncode == 0 else
                        "refused" if "nothing typed" in r.stdout else f"other exit {r.returncode}"] += 1
    w(f"\n# tally {LABEL} (full = exit 0, field == 'cats'; partial = exit 0, field != 'cats'; refused = nothing typed)")
    for case, c in tally.items():
        w(f"  {case:48s} n={sum(c.values()):2d}  " + "  ".join(f"{k}={v}" for k, v in sorted(c.items())))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    w(f"\n# done {LABEL}")
