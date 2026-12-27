"""#412 verifier driver: run `type` (and `hover`/`click`) cases with main's or the branch's abx, optionally with the click
point forced, on local pages served from the scratch copy of stealth-check/www. Prints one line per command.

usage: drive.py <side: main|branch> <cdp port> <cases name>
"""
import os, re, subprocess, sys, time
from pathlib import Path

SP = Path(__file__).parent
SIDE, PORT, CASES = sys.argv[1], sys.argv[2], sys.argv[3]
ABXDIR = {"main": SP / "main/abx", "branch": Path("/Users/dphang/dev/agent-browser-wt/issue-412/abx")}[SIDE]
WEB = "http://127.0.0.1:8781"
RUN = SP / f"run-{SIDE}-{PORT}"
ENV = dict(os.environ, ABX_PORT=PORT, ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="v412")
REF = re.compile(r'^\s*- (\S+) "(.*?)".*\[((?:f\d+)?e\d+)\]')


def abx(*a, force=None):
    env = dict(ENV, FORCE=force) if force else ENV
    p = subprocess.run(["uv", "run", "-q", "--project", str(ABXDIR), "python", str(SP / "force.py"), *a], env=env,
                       capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout, p.stderr


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), None)


def value(out, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}" = "(.*?)"', out, re.M)
    return m and m[1]


CASE_SETS = {
    # the issue's own case: shop Maximum price, forced to the right tenth of the aimed box
    "shop": [("shop/index.html", "spinbutton", "Maximum price", "type", "150", "0.9,0.3", 3),
             ("shop/index.html", "spinbutton", "Maximum price", "type", "150", None, 6)],
    # the fraction sweep over the shop field: every x fraction abx's click_point can draw (0.2..0.8) and the edges
    "sweep": [("shop/index.html", "spinbutton", "Maximum price", "type", "150", f"{fx},{fy}", 1)
              for fx in (0.0, 0.2, 0.5, 0.7, 0.75, 0.8, 0.99) for fy in (0.2, 0.8)],
    "spinonly": [("v412.html", "spinbutton", "Spin only number", "type", "7", None, 3)],
    "tiny": [("v412.html", "spinbutton", n, "type", "7", None, 3) for n in ("Tiny number", "Tiny2 number")],
    "tiny12": [("v412.html", "spinbutton", "Tiny number", "type", "7", None, 12)],
    # rf1 coder: click and hover on the 10 px field
    "tinyacts": [("v412.html", "spinbutton", "Tiny number", c, None, None, 3) for c in ("click", "hover")],
    # r2 verifier: the fix wave's refusal on other narrow fields
    "r2edge": [("v412r2.html", role, n, c, t, None, 3) for role, n, c, t in [
        ("searchbox", "Narrow search", "type", "x"), ("spinbutton", "Narrow nospin", "type", "7"),
        ("spinbutton", "Tiny filled number", "type", "7"), ("textbox", "Narrow text", "type", "7")]],
    # paths the tests do not cover
    "extra": [("v412.html", "spinbutton", n, "type", t, f, 1) for n, t, f in [
        ("Plain number", "150", "0.85,0.25"), ("No spin number", "150", "0.85,0.25"),
        ("CSS rtl number", "150", "0.15,0.25"), ("Clipped number", "7", "0.5,0.5"),
        ("Big number", "150", "0.85,0.25"), ("Padded number", "150", "0.85,0.25"),
        ("Frame number", "150", "0.85,0.25")]]
    + [("v412.html", "combobox", "Datalist text", "type", "ap", "0.95,0.5", 1),
       ("v412.html", "textbox", "Password", "type", "pw", "0.95,0.5", 1),
       ("v412.html", "textbox", "Email", "type", "a@b.c", "0.95,0.5", 1),
       ("v412.html", "searchbox", "Search box", "type", " socks", "0.95,0.5", 1),
       ("v412xo.html", "spinbutton", "Frame number", "type", "150", "0.85,0.25", 1),
       ("v412.html", "spinbutton", "Plain number", "hover", None, "0.85,0.25", 1),
       ("v412.html", "spinbutton", "Plain number", "click", None, "0.85,0.25", 1)],
}

for page, role, name, cmd, text, force, loads in CASE_SETS[CASES]:
    for load in range(loads):
        o = abx("open", f"{WEB}/{page}?v={CASES}{load}")
        s = abx("snapshot")
        r = ref(s[1], role, name) or "e0"
        t0 = time.time()
        args = [cmd, r] + ([text] if text is not None else [])
        c = abx(*args, force=force)
        dt = time.time() - t0
        a = abx("snapshot")
        log = abx("text")
        logs = [l for l in log[1].splitlines() if l.startswith("LOG")]
        print(f"{SIDE} {page} [{name}] force={force} load={load}: {' '.join(args)} -> exit {c[0]} "
              f"line1={(c[1].splitlines() or [''])[0]!r} {dt:.1f}s | after: value={value(a[1], role, name)!r}"
              + (f" | stderr={c[2].strip()[:200]!r}" if c[2].strip() else "")
              + (f" | {' || '.join(logs)}" if logs else ""), flush=True)
