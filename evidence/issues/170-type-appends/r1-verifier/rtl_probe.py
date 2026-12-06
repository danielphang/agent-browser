"""Where Cmd+ArrowRight and Cmd+ArrowLeft put the caret in the dir=rtl input on www/edges.html (value length 18).
Real abx CLI of <tree>: `click` the field (random point), `press` the chord, read the page's selectionStart. Three of
each. Usage: python3 rtl_probe.py <abx project dir> > rtl-probe.txt (headless Chrome 9347, www on 8787, temp profile)."""
import json, os, pathlib, re, subprocess, sys, tempfile, time

TREE = sys.argv[1]
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
RUN = pathlib.Path(tempfile.mkdtemp(prefix="v170-rtl-"))
ENV = {**os.environ, "ABX_PORT": "9347", "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "v170"}


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    print(f"$ abx {' '.join(a)}  [exit {p.returncode}] {p.stdout.splitlines()[0] if p.stdout else p.stderr.strip()}")
    return p


chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           "--remote-debugging-port=9347", f"--user-data-dir={RUN / 'profile'}", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(HERE / "www"), str(RUN / "p.jsonl"),
                        "8787"])
try:
    time.sleep(0.5)
    for chord in ("Meta+ArrowRight", "Meta+ArrowLeft"):
        for i in range(3):
            abx("open", "http://127.0.0.1:8787/edges.html")
            s = abx("snapshot").stdout
            r = re.search(r'^\s*- textbox "Hebrew".*\[(e\d+)\]\s*$', s, re.M)[1]
            abx("click", r)
            abx("press", chord)
            time.sleep(0.3)
            d = json.loads(re.search(r"DUMP(\{.*?\})PMUD", abx("text", "--max", "500000").stdout, re.S)[1])
            print(f"RESULT {chord} run {i + 1}: selectionStart={d['rtlCaret']} of len {len(d['rtl'])}", flush=True)
finally:
    srv.terminate(); chrome.terminate(); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
