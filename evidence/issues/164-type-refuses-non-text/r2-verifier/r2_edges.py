#!/usr/bin/env python3
"""r2 verifier, #164: `abx type <icon> cats` on each case of r2-edges.html (next to this file, with page2.html), with
one abx checkout, `rounds` times. Same harness shape as rf1-coder/late_focus.py.

usage: r2_edges.py <abx project dir> <stealth-check/server.py> <out file> <label> <rounds>
Throwaway Chrome on 9335 (fresh profile), web server on 127.0.0.1:8779 serving temp copies of the pages. Each case
reloads the page. Per case: the abx type command verbatim (argv, exit, wall time, stdout, stderr), the page's LOG
line (clicks by target id, keydowns by focused id), the page title after, and the field's snapshot line."""
import os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from collections import Counter
from pathlib import Path

ABX, SERVER, OUT, LABEL, ROUNDS = sys.argv[1:6]
PORT = 8779
RUN = Path(tempfile.mkdtemp(prefix="r2e164-", dir=os.environ.get("TMPDIR")))
PROFILE, HOME, WWW = RUN / "profile", RUN / "home", RUN / "www"
for d in (PROFILE, HOME, WWW):
    d.mkdir()
for f in ("r2-edges.html", "page2.html"):
    shutil.copy(Path(__file__).with_name(f), WWW / f)
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT="v164")
URL = f"http://127.0.0.1:{PORT}/r2-edges.html"
out = open(OUT, "w")

CASES = [  # (case, icon name, field name)
    ("field focus in setTimeout 400", "Icon timeout 400", "Field 400"),
    ("field focus in setTimeout 800 (past the wait)", "Icon timeout 800", "Field 800"),
    ("navigates 100 ms after the click", "Nav icon 100", "Field nav 100"),
    ("navigates 300 ms after the click", "Nav icon 300", "Field nav 300"),
    ("icon removes itself and focuses its field 100 ms after", "Gone icon 100", "Field gone"),
    ("focusable toggle button (focus stays on it)", "Toggle bold", "Field toggle"),
    ("focus in field, then moved to a button 100 ms after", "Bounce icon", "Field bounce"),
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
            w("page two? " + str("Page two" in txt))
            snap2 = abx("snapshot", log=False).stdout
            after = line(snap2, field)
            w(f"snapshot after [{field}]: {after!r}")
            nkeys = len(re.findall(r"key\(", next((l for l in txt.splitlines() if "LOG:" in l), "")))
            full = bool(after) and '= "cats"' in after
            first = (r.stdout.splitlines() or [""])[0]
            kind = ("full" if r.returncode == 0 and full else f"ok-not-full(keys={nkeys})" if r.returncode == 0 else
                    f"refused:{first}(keys={nkeys})")
            tally[case][kind] += 1
    w(f"\n# tally {LABEL} (full = exit 0, field == 'cats'; ok-not-full = exit 0 and field != 'cats'; refused = exit != 0, its first line; keys = keydowns the page logged)")
    for case, c in tally.items():
        w(f"  {case:58s} n={sum(c.values()):2d}  " + "  ".join(f"{k}={v}" for k, v in sorted(c.items())))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    w(f"\n# done {LABEL}")
