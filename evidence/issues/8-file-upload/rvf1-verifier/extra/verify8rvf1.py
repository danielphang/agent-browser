#!/usr/bin/env python3
"""rvf1-verifier #8: re-check R1-1 (dialog during the chooser wait) and R1-2 (label under a foreign file input) end to
end on a throwaway Chrome (port 9346, web 8796), local pages only. usage: uv run --project abx python verify8rvf1.py <tree> <outdir>"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
HERE = Path(__file__).resolve().parent
SCR = Path(tempfile.gettempdir()) / ("v8rvf1-" + time.strftime("%H%M%S"))
WWW, HOME, FILES, LOG = SCR / "www", SCR / "home", SCR / "files", OUT / "probe.jsonl"
PORT, WEB = 9346, 8796
assert PORT not in {9222, 9333, 9334, 9335, 9336, 9337, 9338, 9339}
shutil.copytree(ROOT / "stealth-check/www", WWW)
for p in ("upload5.html", "upload6.html"):
    shutil.copy(HERE / p, WWW)
HOME.mkdir(parents=True); FILES.mkdir(); OUT.mkdir(parents=True, exist_ok=True); LOG.write_text("")
TR = (OUT / "transcript.txt").open("w")
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_") and k != "VIRTUAL_ENV"}
ENV.update(ABX_HOME=str(HOME), ABX_PROFILE=str(SCR / "profile"), ABX_PORT=str(PORT), ABX_PACE="0", ABX_AGENT="v8rvf1")
BASE = f"http://127.0.0.1:{WEB}"

def abx(*a):
    t = time.time(); p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], capture_output=True, text=True, env=ENV, timeout=120)
    TR.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time()-t:.2f}s]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n"); TR.flush()
    return p

def ref(s, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}"(?: [^\n\[]*)? \[((?:f\d+)?e\d+)\]', s, re.M); return m.group(1) if m else None

def up(tag, wait=3):
    time.sleep(wait)
    ls = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    ls = [l for l in ls if l.get("tag") == tag]
    if not ls: return None
    pid = max(ls, key=lambda l: l["wall"])["pid"]
    return max((l for l in ls if l["pid"] == pid), key=lambda l: l["wall"])

def res(p): return [p.returncode, p.stdout.strip().splitlines()[:4], p.stderr.strip()[-200:]]
def report(name, data):
    line = f"CASE {name} :: {json.dumps(data, default=str)}"
    print(line, flush=True); TR.write(line + "\n\n")
PROBE_KEYS = ("webdriver", "cdpNow", "cdpEver", "untrustedInput", "globals")
def events(tag):
    pl = up(tag)
    return dict(up=[(e["ty"], e["el"], e["tr"], [f["name"] for f in e["files"]]) for e in (pl or {}).get("up") or []],
                probe=pl and {k: pl[k] for k in PROBE_KEYS})

srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
try:
    for _ in range(50):
        try: urllib.request.urlopen(BASE + "/upload6.html", timeout=0.5); break
        except OSError: time.sleep(0.1)
    a = FILES / "a.txt"; a.write_text("AAA\n")
    def fresh(page, tag):
        abx("open", f"{BASE}/{page}?tag={tag}"); return abx("snapshot").stdout

    # R1-1: alert opens 100 ms after the click returned, i.e. while upload waits for the chooser; then input.click()
    for i in range(3):
        s = fresh("upload6.html", f"d{i}"); report(f"R1-1.{i} snapshot", s)
        report(f"R1-1.{i} upload via 'Attach slowly' (expect exit 0, dialog line, uploaded: a.txt)", res(abx("upload", ref(s, "button", "Attach slowly") or "e0", str(a))))
        report(f"R1-1.{i} next snapshot (expect exit 0, page answers)", res(abx("snapshot")))
        report(f"R1-1.{i} page events (expect change on slowin with a.txt)", events(f"d{i}"))

    # R1-2: the c2 verifier's CASE L2 (label text ref under the foreign #decoy2) and the label ref itself
    s = fresh("upload5.html", "l2"); report("R1-2 L0 snapshot", s)
    report("R1-2 L2 upload via label text ref (expect refused covered, no uploaded:)", res(abx("upload", ref(s, "StaticText", "Own label text") or "e0", str(a))))
    report("R1-2 L2 page events (expect none)", events("l2"))
    s = fresh("upload5.html", "l3")
    report("R1-2 L3 upload via Own input ref (expect refused covered, as on c2)", res(abx("upload", ref(s, "button", "Own input") or "e0", str(a))))
    report("R1-2 L3 page events (expect none)", events("l3"))
    # positive controls: the label's OWN transparent input over its text, and a plain label text ref
    s = fresh("upload6.html", "p1"); report("P snapshot", s)
    report("R1-2 P1 upload via label text whose own transparent input covers it (expect exit 0 uploaded:)", res(abx("upload", ref(s, "StaticText", "Own cover text") or "e0", str(a))))
    report("R1-2 P1 page events (expect change on owncover)", events("p1"))
    s = fresh("upload6.html", "p2")
    report("R1-2 P2 upload via plain label text ref (expect exit 0 uploaded:)", res(abx("upload", ref(s, "StaticText", "Plain label") or "e0", str(a))))
    report("R1-2 P2 page events (expect change on plain)", events("p2"))
finally:
    for sig in ("-TERM", "-9"):
        subprocess.run(["pkill", sig, "-f", f"user-data-dir={SCR}"], capture_output=True); time.sleep(1)
    srv.terminate()
