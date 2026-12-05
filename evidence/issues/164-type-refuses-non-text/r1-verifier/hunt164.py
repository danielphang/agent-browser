#!/usr/bin/env python3
"""r1 verifier hunt for #164: run `abx type` on each case of stealth-check/www/v164hunt.html with one abx checkout.

usage: hunt164.py <abx project dir> <www dir> <out file> <label>
Throwaway Chrome on 9335 (fresh profile), web server on 127.0.0.1:8779. Each case reloads the page first, so cases
do not see each other's state. For each case: the abx type command verbatim (argv, exit, stdout, stderr), then the
page's LOG line (clicks by target id, keydowns by focused id) and the snapshot line(s) for the case."""
import os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ABX, WWW, OUT, LABEL = sys.argv[1:5]
PORT = 8779
RUN = Path(tempfile.mkdtemp(prefix="hunt164-", dir=os.environ.get("TMPDIR")))
PROFILE, HOME = RUN / "profile", RUN / "home"
PROFILE.mkdir(); HOME.mkdir()
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT="v164")
URL = f"http://127.0.0.1:{PORT}/v164hunt.html"
SC = Path(WWW).parent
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
    ("native button", "Submit order", "hi ", [], ["Submit order"]),
    ("disabled input", "Disabled field", "hi ", [], ["Disabled field"]),
    ("readonly input --clear", "Readonly field", "hi ", ["--clear"], ["Readonly field"]),
    ("normal input", "Normal field", "Hi there", [], ["Normal field"]),
    ("readonly textarea", "Readonly area", "hi ", [], ["Readonly area"]),
    ("input in disabled fieldset", "Fieldset disabled field", "hi ", [], ["Fieldset disabled field"]),
    ("checkbox", "Agree box", "hi ", [], ["Agree box"]),
    ("native select", "Size", "L", [], ["Size"]),
    ("link", "Plain link", "hi ", [], ["Plain link"]),
    ("number input", "Number field", "42", [], ["Number field"]),
    ("role=button search icon focuses a field", "Search icon", "cats", [], ["Search query"]),
    ("role=button replaces itself with a focused input", "Open search", "dogs", [], ["Swapped query", "Open search"]),
    ("role=button navigates", "Go elsewhere", "hi ", [], []),
    ("field whose click moves focus to a button", "Opens modal", "hi ", [], ["Opens modal", "Close modal"]),
    ("field that refuses focus (mousedown preventDefault)", "Refuses focus", "hi ", [], ["Refuses focus"]),
    ("field in open shadow root", "Open shadow field", "abc", [], ["Open shadow field"]),
    ("field in closed shadow root", "Closed shadow field", "abc", [], ["Closed shadow field"]),
    ("contenteditable role=textbox", "Rich editor", "abc", [], ["Rich editor"]),
    ("custom role=textbox tabindex=0 (keydown handler)", "Custom textbox", "abc", [], ["Custom textbox"]),
    ("button role=combobox opening a listbox with type-ahead", "Fruit", "b", [], ["Fruit", "Banana"]),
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
