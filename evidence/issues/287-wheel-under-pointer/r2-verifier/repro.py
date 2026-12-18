"""Verifier r2 #287: rf1-coder/repro.py unchanged but for the default scratch dir and three regression scenarios
(farjank, farbusy, farsnap: r2-verifier/www-extra). Was: coder fix wave 1 #287: r1-verifier/repro.py with its own ports, a self-started page server, a scenario filter and
two more scenarios (maptall: map.html?tall, the map under the first point tried in any window; gridfull: a grid that
fills the viewport, so no point wheels the page).

usage: python3 repro.py <abx project dir> <label> <WxH> <runs> <out.jsonl> [scenario,scenario,...]
Starts Chrome (--headless=new, fresh profile, port 9393) and a page server on 127.0.0.1:8843 over $RF287/www (the
branch's stealth-check/www, which now holds r1-verifier/www-extra's skipmain and grid90 too, plus its panelform and far), then drives the real abx CLI. Each
scenario: a fresh load, a snapshot, a first act that leaves the pointer (and focus) somewhere, then the far act. Prints
and appends one JSON line per run: exit codes, the far act's first line, its wall time, the page's status line after."""
import json, os, re, shutil, signal, subprocess, sys, time

ABX, LABEL, SIZE, RUNS, OUT = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
ONLY = set(sys.argv[6].split(",")) if len(sys.argv) > 6 else None
S = os.environ.get("RF287", "/private/tmp/claude-501/-Users-dphang-dev-agent-browser/"
                   "cafcf137-83bc-4df2-8951-21474336a918/scratchpad/r2v287")
PORT, HTTP = 9393, 8843
BASE = f"http://127.0.0.1:{HTTP}"
SCEN = [  # name, page, first (cmd, role, name, text), far (cmd, role, name, text)
    ("grid", "grid", ("click", "button", "Row 3", None), ("click", "button", "Export all", None)),
    ("sidenav", "sidenav", ("click", "button", "Section 3", None), ("click", "button", "Next page: Install", None)),
    ("longform", "longform", ("type", "spinbutton", "Guests", "12"), ("type", "textbox", "Name", "Ana")),
    ("map", "map", ("click", "button", "Zoom in", None), ("click", "button", "Show all stores", None)),
    ("maptall", "map.html?tall&x=", ("click", "button", "Zoom in", None), ("click", "button", "Show all stores", None)),
    ("grid-hover", "grid", ("click", "button", "Row 3", None), ("hover", "button", "Export all", None)),
    ("grid90", "grid90", ("click", "button", "Row 3", None), ("click", "button", "Export all", None)),
    ("skipmain", "skipmain", ("click", "button", "Row 3", None), ("click", "button", "Export all", None)),
    ("gridfull", "gridfull", ("click", "button", "Row 3", None), ("click", "button", "Export all", None)),
    ("maptiles", "maptiles", ("click", "button", "Zoom in", None), ("click", "button", "Show all stores", None)),
    ("panelform", "panelform", ("type", "spinbutton", "Guests", "12"), ("type", "textbox", "Name", "Ana")),
    ("far", "far", ("click", "button", "Near", None), ("click", "button", "Go", None)),
    ("farjank", "farjank", ("click", "button", "Near", None), ("click", "button", "Go", None)),
    ("farbusy", "farbusy", ("click", "button", "Near", None), ("click", "button", "Go", None)),
    ("farsnap", "farsnap", ("click", "button", "Near", None), ("click", "button", "Go", None)),
]
env = dict(os.environ, ABX_PORT=str(PORT), ABX_HOME=f"{S}/home-{LABEL}", ABX_PROFILE=f"{S}/prof-{LABEL}", ABX_PACE="0",
           ABX_AGENT="rf287")


def abx(*a):
    t = time.monotonic()
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=env, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr), round(time.monotonic() - t, 2)


def ref(snap, role, name):
    m = re.search(re.escape(f'{role} "{name}"') + r'.*?\[(e\d+)\]', snap)
    return m.group(1) if m else "e0"


def state():
    out = abx("text")[1]
    return next((ln for ln in out.splitlines() if re.match(r"(grid|nav|guests|zoom|page)=", ln)), "")


def url(pg, tag):
    return f"{BASE}/{pg}{'' if '.html' in pg else '.html?x='}{tag}"


shutil.rmtree(f"{S}/prof-{LABEL}", ignore_errors=True)
shutil.rmtree(f"{S}/home-{LABEL}", ignore_errors=True)
w, h = SIZE.split("x")
server = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..",
                                                        "..", "stealth-check", "server.py"),
                           f"{S}/www", f"{S}/probe-{LABEL}.jsonl", str(HTTP)],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
chrome = subprocess.Popen(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                           f"--remote-debugging-port={PORT}", f"--user-data-dir={S}/prof-{LABEL}",
                           f"--window-size={w},{h}", "--no-first-run", "about:blank"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(2)
try:
    with open(OUT, "a") as f:
        for name, pg, first, far in SCEN:
            if ONLY and name not in ONLY:
                continue
            for i in range(RUNS):
                o = abx("open", url(pg, f"rf{name}{i}"))
                s = abx("snapshot")
                a = abx(first[0], ref(s[1], first[1], first[2]), *([first[3]] if first[3] else []))
                b = abx(far[0], ref(s[1], far[1], far[2]), *([far[3]] if far[3] else []))
                st = state()
                rec = {"label": LABEL, "size": SIZE, "scenario": name, "run": i, "exits": [o[0], s[0], a[0], b[0]],
                       "first_line1": a[1].splitlines()[0] if a[1] else "",
                       "far_line1": b[1].splitlines()[0] if b[1] else "", "far_seconds": b[2], "state": st}
                print(json.dumps(rec), flush=True)
                f.write(json.dumps(rec) + "\n")
finally:
    chrome.send_signal(signal.SIGTERM)
    chrome.wait(timeout=10)
    server.terminate()
