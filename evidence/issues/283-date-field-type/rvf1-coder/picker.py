"""#283 rvf1 coder: on a date field whose page stretches the calendar button over the box (r1-verifier/edge/www/edge.html
"Stretch date"), what can an agent do after `type` refuses with `covered by button "Show date picker ..."`?
usage: picker.py <abx project dir> <www dir>. Throwaway Chrome on 9347 (fresh profile), stealth-check/server.py on 8792."""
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


def ref(out, pat):
    m = re.search(pat + r".*\[(e\d+)\]", out)
    return m[1] if m else "e0"


def stretch_value():
    s = abx("snapshot", "--all", "--find", "Stretch date").stdout
    m = re.search(r'Date "Stretch date"[^\n]*= "(.*?)"', s)
    print("VALUE", m and m[1], flush=True)


try:
    time.sleep(0.5)
    for keys in (["ArrowRight", "Enter"], ["Escape"]):
        print(f"\n### open the calendar with its button, then press {keys}", flush=True)
        abx("open", "http://127.0.0.1:8792/edge.html")
        s = abx("snapshot", "--all").stdout
        field = ref(s, r'Date "Stretch date"')
        button = ref(s.split('Date "Stretch date"', 1)[1], r'button "Show date picker')
        abx("type", field, "02/16/2029", "--clear")
        abx("click", button)
        abx("snapshot")
        abx("screenshot", str(Path(os.environ.get("C283_OUT", ".")) / f"picker-{keys[0]}.png"))
        for k in keys:
            abx("press", k)
        stretch_value()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
