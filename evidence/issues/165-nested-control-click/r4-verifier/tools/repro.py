"""#165 r1 verifier: the issue's proof on card.html plus hunt.html shapes, run the same way against any abx checkout.
usage: python repro.py <abx project dir> <www dir (stealth-check/www plus hunt.html)> <out file> [clicks]
Throwaway Chrome on port 9347 (never 9222/9333/9334/9335), local server on 8797, profile in a temp dir.
Each case prints what abx printed (exit, first line, url line) and the mousedowns the page logged since the step."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ABX, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
N = int(sys.argv[4]) if len(sys.argv) > 4 else 20
PORT, WEB = 9347, 8798  # r4 verifier: 8797 is held by an orphaned r3 server
RUN = Path(tempfile.mkdtemp(prefix="v165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"),
           ABX_PACE="0", ABX_AGENT="v165")
out = OUT.open("w")


def say(s):
    print(s, flush=True)
    out.write(s + "\n")


def abx(*a, quiet=False):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    if not quiet:
        say(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}".rstrip())
    return p


def downs(page):
    best = {}
    for ln in LOG.read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if l.get("page", "").endswith(page) and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return [c["el"] for l in sorted(best.values(), key=lambda l: l["wall"]) for c in l["x"]["clicks"]]


def keys(page):
    best = {}
    for ln in LOG.read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if l.get("page", "").endswith(page) and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return [(k.get("key"), k.get("el")) for l in best.values() for k in l["x"].get("keys", []) if k.get("ty") == "d"
            or k.get("type") == "keydown"]


def refs(snap):
    return {(m[1], m[2]): m[3] for m in re.finditer(r'- (\S+) "([^"]*)".*?\[(e\d+)\]', snap)}


def line(p, start):
    return next((l for l in p.stdout.splitlines() if l.startswith(start)), None)


def repeat(page, label, cmd, ref, n):
    before = len(downs(page))
    rs = [abx(cmd, ref, quiet=True) for _ in range(n)]
    time.sleep(1.5)
    got = downs(page)[before:]
    printed = {}
    for r in rs:
        k = (r.returncode, (r.stdout + r.stderr).splitlines()[0] if (r.stdout + r.stderr) else "")
        printed[k] = printed.get(k, 0) + 1
    urls = {}
    for r in rs:
        u = line(r, "url=")
        urls[u] = urls.get(u, 0) + 1
    tally = {e: got.count(e) for e in dict.fromkeys(got)}
    say(f"RESULT {label}: {cmd} {ref} x{n}: printed={printed} mousedowns={tally} url lines={urls}")
    return rs, got


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), str(WEB)])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{WEB}/card.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    say(f"abx project: {ABX}  run dir: {RUN}  clicks per case: {N}")

    # 1 the issue's proof: card.html ------------------------------------------------------------------------------------
    abx("open", f"http://127.0.0.1:{WEB}/card.html?tag=v165")
    r = refs(abx("snapshot").stdout)
    card, full, cart, item = r.get(("link", "Red shoe")), r.get(("link", "Blue shoe")), r.get(("button", "Add to cart")), \
        r.get(("menuitem", "Products"))
    repeat("card.html", "card Red shoe (button fills bottom half)", "click", card, N)
    repeat("card.html", "card Blue shoe (button fills 85%)", "click", full, 3)
    repeat("card.html", "inner Add to cart by its own ref", "click", cart, 3)
    repeat("card.html", "hover card Blue shoe (button fills 85%)", "hover", full, 3)
    repeat("card.html", "hover card Red shoe", "hover", card, 3)
    t = abx("text", quiet=True)
    say("RESULT card.html page hits line: " + (next((l for l in t.stdout.splitlines() if "hits:" in l), "?")))

    # 2 hunt shapes: every action on a freshly opened page, so a followed link or a typed value never carries over ------
    KEYS = {"save": ("menuitem", "Save Ctrl+S"), "tile": ("link", "Green shoe"), "row": ("link", "Invoice 42"),
            "tab": ("tab", "Inbox Close Inbox"), "cb": ("combobox", "City"), "ed": ("textbox", "Notes")}
    abx("open", f"http://127.0.0.1:{WEB}/hunt.html?tag=v165h")
    abx("snapshot")

    def fresh(key, cmd, *rest):
        abx("open", f"http://127.0.0.1:{WEB}/hunt.html?tag=v165h", quiet=True)
        ref = refs(abx("snapshot", quiet=True).stdout).get(KEYS[key])
        before = len(downs("hunt.html"))
        p = abx(cmd, ref or "e0", *rest, quiet=True)
        time.sleep(0.6)
        t = abx("text", quiet=True).stdout
        snap = abx("snapshot", quiet=True).stdout
        hits = next((l for l in t.splitlines() if "hits:" in l), "?")
        return (p.returncode, ((p.stdout + p.stderr).splitlines() or [""])[0], line(p, "url="),
                downs("hunt.html")[before:], hits.strip(), snap, t)

    M = max(N // 2, 1)
    for label, key in [("menu item holding its link + shortcut hint", "save"),
                       ("image tile whose only text is its icon cart button", "tile"),
                       ("row holding an onclick Delete span with no role", "row"),
                       ("tab holding its link + close button, no padding", "tab")]:
        rs = [fresh(key, "click") for _ in range(M)]
        tally = {}
        for r in rs:
            k = (r[0], r[1], r[2], tuple(r[3]), r[4])
            tally[k] = tally.get(k, 0) + 1
        say(f"RESULT {label}: click x{M} on a fresh page each: (exit, line1, url line, mousedowns, page hits) -> count")
        for k, v in tally.items():
            say(f"    {v}x {k}")
    for label, key, field in [("combobox wrapper (ARIA 1.1) holding input + toggle", "cb", "City name"),
                              ("contenteditable textbox holding a link", "ed", "Notes")]:
        tally = {}
        for _ in range(3):
            r = fresh(key, "type", "Paris")
            val = [l.strip() for l in r[5].splitlines() if field in l]
            k = (r[0], r[1], tuple(r[3]), r[4], tuple(val), next((l for l in r[6].splitlines() if "See" in l), ""))
            tally[k] = tally.get(k, 0) + 1
        say(f"RESULT {label}: type 'Paris' x3 on a fresh page each: (exit, line1, mousedowns, hits, field line, editor text)")
        for k, v in tally.items():
            say(f"    {v}x {k}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    out.close()
