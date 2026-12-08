"""#283 rvf1 coder: the SKILL.md recipe for a date field under its own stretched calendar button, end to end on
www/stretch.html: type is refused, the button is refused, then Tab in from the field before it and set each part with
arrow keys to 02/16/2029 (from 01/02/2027: Month +1, Day +14, Year +2). Also Shift+Tab in from the field after it.
usage: recipe.py <abx project dir> <www dir>. Throwaway Chrome on 9347 (fresh profile), stealth-check/server.py on 8792."""
import os, re, subprocess, sys, tempfile, time
from pathlib import Path

ABX, WWW = Path(sys.argv[1]), Path(sys.argv[2])
SERVER = Path(__file__).resolve().parents[4] / "stealth-check/server.py"
RUN = Path(tempfile.mkdtemp(prefix="abx283c-"))
ENV = dict(os.environ, ABX_PORT="9347", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="c283")
srv = subprocess.Popen([sys.executable, str(SERVER), str(WWW), str(RUN / "log.jsonl"), "8792"])


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def refs():
    abx("open", "http://127.0.0.1:8792/stretch.html")
    s = abx("snapshot", "--all").stdout
    r = lambda pat: re.search(pat + r'.*\[(e\d+)\]', s)[1]
    return r(r'textbox "Guest name"'), r(r'Date "Stretch date"'), r(r'button "Show date picker'), r(r'textbox "Notes"')


def value():
    s = abx("snapshot", "--all", "--find", "Stretch date").stdout
    m = re.search(r'Date "Stretch date"[^\n]*= "(.*?)"', s)
    print("VALUE", m and m[1], flush=True)
    return m and m[1]


ARROWS = ["ArrowUp"] + ["Tab"] + ["ArrowUp"] * 14 + ["Tab"] + ["ArrowUp"] * 2
try:
    time.sleep(0.5)
    results = []
    for run in range(3):
        print(f"\n### run {run + 1}: from the field before, Tab", flush=True)
        name, field, button, notes = refs()
        abx("type", field, "02/16/2029", "--clear")
        abx("click", button)
        abx("type", name, "Ada")
        for k in ["Tab"] + ARROWS:
            abx("press", k)
        results.append(("Tab", value()))
    for run in range(3):
        print(f"\n### run {run + 1}: from the field after, Shift+Tab lands on Year (the last part)", flush=True)
        name, field, button, notes = refs()
        abx("type", notes, "x")
        for k in ["Shift+Tab", "ArrowUp", "ArrowUp", "Shift+Tab"] + ["ArrowUp"] * 14 + ["Shift+Tab", "ArrowUp"]:
            abx("press", k)
        results.append(("Shift+Tab", value()))
    print("RESULTS", results)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
