"""#283 rvf1 coder, part 2: on the stretched-picker date field, `click` the field's own ref (not the hidden button) and
see what opens; then the keyboard route (Tab to the field, arrow keys per part). Same setup as picker.py."""
import os, re, subprocess, sys, tempfile, time
from pathlib import Path

ABX, WWW = Path(sys.argv[1]), Path(sys.argv[2])
SERVER = Path(__file__).resolve().parents[4] / "stealth-check/server.py"
RUN = Path(tempfile.mkdtemp(prefix="abx283c-"))
ENV = dict(os.environ, ABX_PORT="9347", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="c283")
OUT = Path(os.environ.get("C283_OUT", "."))
srv = subprocess.Popen([sys.executable, str(SERVER), str(WWW), str(RUN / "log.jsonl"), "8792"])


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def stretch():
    abx("open", "http://127.0.0.1:8792/edge.html")
    s = abx("snapshot", "--all", "--find", "Stretch date").stdout
    return re.search(r'Date "Stretch date".*\[(e\d+)\]', s)[1]


def value():
    s = abx("snapshot", "--all", "--find", "Stretch date").stdout
    m = re.search(r'Date "Stretch date"[^\n]*= "(.*?)"', s)
    print("VALUE", m and m[1], flush=True)


try:
    time.sleep(0.5)
    for keys in (["ArrowRight", "Enter"], ["PageDown", "Enter"]):
        print(f"\n### click the field's ref, then press {keys}", flush=True)
        field = stretch()
        abx("click", field)
        abx("snapshot")
        abx("screenshot", str(OUT / f"picker2-click-{keys[0]}.png"))
        for k in keys:
            abx("press", k)
        value()
    print("\n### keyboard: Tab into the field from the page, ArrowUp on Month, Tab, ArrowUp on Day", flush=True)
    stretch()
    for k in ["Tab", "ArrowUp", "Tab", "ArrowUp"]:
        abx("press", k)
    value()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
