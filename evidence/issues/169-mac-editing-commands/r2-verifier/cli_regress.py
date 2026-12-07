"""#169 verifier: the same `abx press` reproductions through the real CLI, once per abx tree (main, branch).

Usage: python3 cli_regress.py <abx project dir> <label> <www dir> <out.jsonl>
Starts a throwaway headless Chrome on 9337 (profile in a temp dir) and points abx at it (ABX_PORT only,
ABX_PACE=0); serves <www dir> on 127.0.0.1:8779 with stealth-check/server.py; kills both at the end.
One JSON line per scenario: the commands' exit codes, the page status before and after the press.
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import time

TREE, LABEL, WWW, OUT = sys.argv[1:5]
ROOT = pathlib.Path(__file__).resolve().parents[4]
PORT, WEB = int(__import__("os").environ.get("V169_PORT", 9337)), int(__import__("os").environ.get("V169_WEB", 8779))
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"v169-{LABEL}-"))
# Headless Chrome started here, abx pointed at it by ABX_PORT alone ("the Chrome on that port"): a headed throwaway
# Chrome stalled (commands 5-120 s, timeouts) once the locked screen's display powered off (attempt2-headed-slow/).
ENV = {**__import__("os").environ, "ABX_PORT": str(PORT), "ABX_HOME": str(RUN / "home"), "ABX_PACE": "0",
       "ABX_AGENT": "v169"}
BASE = f"http://127.0.0.1:{WEB}"
TRANSCRIPT = pathlib.Path(OUT).with_suffix(".transcript.txt")

PAGE_KEYS = ["Meta+ArrowUp", "Meta+ArrowDown", "Home", "End", "PageUp", "PageDown", "ArrowUp", "ArrowDown", "Space",
             "Shift+Space", "Alt+ArrowUp", "Alt+ArrowDown", "Control+ArrowUp", "Control+ArrowDown", "Alt+PageDown",
             "Shift+PageDown", "Shift+ArrowDown", "Meta+Space", "Alt+Space", "Escape", "Tab"]
TA_KEYS = ["Meta+ArrowLeft", "Meta+ArrowUp", "Meta+Backspace", "Shift+Meta+ArrowUp", "Alt+Backspace", "Alt+ArrowLeft",
           "Alt+ArrowUp", "Control+ArrowLeft", "Control+Backspace", "ArrowLeft", "ArrowUp", "Backspace", "Home", "End",
           "PageUp", "Shift+Home", "Enter", "Shift+Enter", "Meta+Enter", "Control+Enter", "Alt+Enter", "Space",
           "Shift+Space", "Meta+Space", "Control+Space", "Alt+Space", "Tab", "Escape"]
TA_START_KEYS = ["Meta+ArrowRight", "Meta+ArrowDown", "End", "Control+ArrowRight", "Alt+ArrowRight", "PageDown"]
IN_KEYS = ["Meta+ArrowLeft", "Meta+ArrowUp", "Meta+Backspace", "Alt+Backspace", "Home", "End", "ArrowUp",
           "Control+ArrowLeft", "Enter", "Meta+Enter"]
CE_KEYS = ["Meta+ArrowLeft", "Meta+Backspace", "Alt+Backspace", "Meta+ArrowUp", "Home", "Enter", "Shift+Enter",
           "Meta+Enter"]
PD_KEYS = ["Meta+ArrowUp", "Space", "Meta+ArrowDown"]


def abx(*a):
    t0 = time.time()
    try:
        p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                           timeout=120, cwd=ROOT)
    except subprocess.TimeoutExpired:
        p = subprocess.CompletedProcess(a, -9, "", "TIMEOUT after 120 s")
    with TRANSCRIPT.open("a") as f:
        f.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time() - t0:.2f}s]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    return p


def status():
    m = re.search(r"ST(\{.*?\})TS", abx("text").stdout)
    return json.loads(m[1]) if m else None


ONLY = {tuple(x.split("|")) for x in __import__("os").environ.get("V169_ONLY", "").split(";") if x}  # rerun subset


def scenario(name, url, key, scroll=False):
    if ONLY and (name, key) not in ONLY:
        return
    o = abx("open", url)
    sc = abx("scroll", "down", "2000").returncode if scroll else None
    time.sleep(0.8)
    before = status()
    p = abx("press", key)
    time.sleep(1.2)
    after = status()
    row = {"tree": LABEL, "scenario": name, "key": key, "open": o.returncode, "scroll": sc, "press": p.returncode,
           "press_out": p.stdout.split("\n")[0], "before": before, "after": after}
    print(json.dumps(row), flush=True)
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")


def issue_repro():
    """The issue's Done-when on stealth-check/www/keys.html, command for command."""
    def keys_status():
        return re.search(r"scrollY=\d+ caret=\d+-\d+ chord=\S*", abx("text").stdout)[0]
    steps = []
    for a in (["open", f"{BASE}/keys.html"], ["scroll", "down", "2000"], None, ["press", "Meta+ArrowUp"], "sleep",
              None):
        if a == "sleep":
            time.sleep(1.5)
        elif a is None:
            steps.append(("status", keys_status()))
        else:
            steps.append((" ".join(a), abx(*a).returncode))
    snap = abx("snapshot").stdout
    m = re.search(r'textbox "Notes".*?\[(e\d+)\]', snap)
    for a in (["type", m[1] if m else "e0", "hello world"], None, ["press", "Meta+ArrowLeft"], "sleep", None,
              ["press", "Meta+Enter"], "sleep", None):
        if a == "sleep":
            time.sleep(1.0)
        elif a is None:
            steps.append(("status", keys_status()))
        else:
            steps.append((" ".join(a), abx(*a).returncode))
    row = {"tree": LABEL, "scenario": "issue Done-when on keys.html", "steps": steps}
    print(json.dumps(row), flush=True)
    with open(OUT, "a") as f:
        f.write(json.dumps(row) + "\n")


def main():
    chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                               f"--remote-debugging-port={PORT}", f"--user-data-dir={RUN / 'profile'}",
                               "--window-size=1280,800", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), WWW, str(RUN / "probe.jsonl"),
                            str(WEB)])
    try:
        time.sleep(0.5)
        if not ONLY:
            issue_repro()
        for k in PAGE_KEYS:
            scenario("page", f"{BASE}/vkeys.html", k, scroll=True)
        for k in PD_KEYS:
            scenario("page-preventDefault", f"{BASE}/vkeys.html?pd=1", k, scroll=True)
        for k in TA_KEYS:
            scenario("textarea-caret-end", f"{BASE}/vkeys.html?f=ta", k)
        for k in TA_START_KEYS:
            scenario("textarea-caret-3", f"{BASE}/vkeys.html?f=ta&c=3", k)
        for k in ["Meta+ArrowLeft", "Meta+Backspace"]:
            scenario("textarea-preventDefault", f"{BASE}/vkeys.html?f=ta&pd=1", k)
        for k in ["Home", "End", "Shift+Home"]:  # field focused, page scrolled: run only with V169_ONLY (added after the full run)
            if ONLY:
                scenario("textarea-caret-end-page-scrolled", f"{BASE}/vkeys.html?f=ta", k, scroll=True)
        for k in IN_KEYS:
            scenario("input-caret-end", f"{BASE}/vkeys.html?f=in", k)
        for k in CE_KEYS:
            scenario("contenteditable-caret-end", f"{BASE}/vkeys.html?f=ce", k)
        if ONLY:
            return
        # type --clear (clear_key_events now reads selectAll from the table)
        abx("open", f"{BASE}/vkeys.html")
        snap = abx("snapshot").stdout
        m = re.search(r'textbox "Line".*?\[(e\d+)\]', snap)
        t = abx("type", "--clear", m[1] if m else "e0", "xyz")
        row = {"tree": LABEL, "scenario": "type --clear", "key": None, "type": t.returncode,
               "type_out": t.stdout.split("\n")[0], "after": status()}
        print(json.dumps(row), flush=True)
        with open(OUT, "a") as f:
            f.write(json.dumps(row) + "\n")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)


main()
