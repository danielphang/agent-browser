"""#283 rvf1 coder: the SKILL.md recipe for a date field under its own stretched calendar button, end to end on
www/stretch.html, focusing the field before it with `click` (recipe.py used `type`): type is refused, the button is
refused, then Tab in and set each part with arrow keys, up to 02/16/2029 (Month +1, Day +14, Year +2) and down to
12/30/2026 (Month -1 wraps to 12, Day -3 wraps 1 -> 31 -> 30, Year -1).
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
DOWN = ["ArrowDown", "Tab"] + ["ArrowDown"] * 3 + ["Tab", "ArrowDown"]
try:
    time.sleep(0.5)
    results = []
    for target, keys in (("2029-02-16", ARROWS), ("2026-12-30", DOWN)):
        for run in range(3):
            print(f"\n### run {run + 1}: click the field before, Tab, arrows to {target}", flush=True)
            name, field, button, notes = refs()
            abx("type", field, "02/16/2029", "--clear")
            abx("click", button)
            abx("click", name)
            for k in ["Tab"] + keys:
                abx("press", k)
            results.append((target, value()))
    print("RESULTS", results)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
