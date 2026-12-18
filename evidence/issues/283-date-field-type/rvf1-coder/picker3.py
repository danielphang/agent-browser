"""#283 rvf1 coder, part 3: after `click` on the stretched-picker field's ref, where is the keyboard? Press Escape (closes
a calendar if one opened) and arrow keys, and read the value. Same setup as picker.py."""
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
    for keys in (["ArrowUp"], ["Escape", "ArrowUp"], ["Escape", "Tab", "ArrowUp"]):
        print(f"\n### click the field's ref, then press {keys}", flush=True)
        abx("click", stretch())
        for k in keys:
            abx("press", k)
        value()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
