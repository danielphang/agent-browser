#!/usr/bin/env python3
"""rvf1 VERIFIER hunt (copy of rvf1-coder/rvf1hunt.py plus three cases) for #164 review RV1/RV2 (r1-verifier/hunt164.py with these cases and page): run `abx type`
on each case of rvf1-coder/www/rvf1vhunt.html with one abx checkout.

usage: rvf1hunt.py <abx project dir> <www dir> <out file> <label> <stealth-check dir (holds server.py)>
Throwaway Chrome on 9335 (fresh profile), web server on 127.0.0.1:8779. Each case reloads the page first, so cases
do not see each other's state. For each case: the abx type command verbatim (argv, exit, stdout, stderr), then the
page's LOG line (clicks by target id, keydowns by focused id) and the snapshot line(s) for the case."""
import os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ABX, WWW, OUT, LABEL, SC = sys.argv[1:6]
PORT = 8779
RUN = Path(tempfile.mkdtemp(prefix="rvf1vhunt-", dir=os.environ.get("TMPDIR")))
PROFILE, HOME = RUN / "profile", RUN / "home"
PROFILE.mkdir(); HOME.mkdir()
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT="v164")
URL = f"http://127.0.0.1:{PORT}/rvf1vhunt.html"
SC = Path(SC)
out = open(OUT, "w")


def w(s=""):
    out.write(s + "\n"); out.flush()


def abx(*a, log=True):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=ENV, capture_output=True, text=True, timeout=120)
    if log:
        w(f"$ abx {' '.join(repr(x) if ' ' in x or not x else x for x in a)}\n[exit {p.returncode}] [{time.time()-t0:.2f}s]"
          f"\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}")
    return p


def ref(snap, name):
    for ln in snap.splitlines():
        if f'"{name}"' in ln and (m := re.findall(r"\[(\w+)\]", ln)):
            return m[-1]


# (case, snapshot name, text, extra args, snapshot names to show after)
CASES = [
    ("RV2 native <button> search icon focuses a field", "Search button", "cats", [], ["Query one"]),
    ("RV2 <a href> search icon focuses a field", "Search link", "cats", [], ["Query two"]),
    ("RV1 <button role=combobox> moves focus to its listbox (type-ahead there)", "Fruit list", "b", [],
     ["Fruit list", "Banana"]),
    ("RV1 <button role=combobox> keeps focus (type-ahead on the button)", "Veg picker", "l", [], ["Veg picker"]),
    ("RV1 disabled <button role=combobox>", "Closed picker", "x", [], ["Closed picker"]),
    ("RV1 extra: <button role=combobox> whose click focuses a search input in its popup", "City picker", "rome", [],
     ["City search"]),
    ("RV1 extra: <button role=combobox> disabled by <fieldset disabled>", "Fieldset picker", "x", [], ["Fieldset picker"]),
    ("RV3 extra: readonly input prints (readonly) and is refused", "Readonly query", "x", ["--clear"], ["Readonly query"]),
]

srv = subprocess.Popen([sys.executable, str(SC / "server.py"), WWW, str(RUN / "probe.jsonl"), str(PORT)])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(URL, timeout=0.5); break
        except OSError:
            time.sleep(0.1)
    w(f"# {LABEL}: abx project {ABX}; page {URL}; run dir {RUN}")
    for case, name, text, extra, show in CASES:
        w(f"\n===== CASE: {case}")
        abx("open", URL, log=False)
        snap = abx("snapshot", log=False).stdout
        r = ref(snap, name)
        w(f"snapshot line before: {next((l.strip() for l in snap.splitlines() if f'\"{name}\"' in l), None)!r}")
        abx("type", r or "e0", text, *extra)
        time.sleep(1.0)
        txt = abx("text", log=False).stdout
        w("page " + next((l.strip() for l in txt.splitlines() if l.strip().startswith("LOG:")), "LOG line not found (page left?)"))
        w("page text head: " + repr(txt.splitlines()[:2]))
        snap2 = abx("snapshot", log=False).stdout
        for n in show:
            w(f"snapshot after [{n}]: {next((l.strip() for l in snap2.splitlines() if f'\"{n}\"' in l), None)!r}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    w(f"\n# done {LABEL}")
