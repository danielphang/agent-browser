#!/usr/bin/env python3
"""c2-verifier #8 (burn-down loop 3, round 4): re-check V3-1/V3-2/rebase fixes and run the same reproduction on main and
the branch. Throwaway Chrome (port 9346, web 8796), local pages only (stealth-check/www + this folder's pages).
K1/K4 click-cover wording x8 (is the main-vs-branch message difference random?). usage: uv run --project abx python verify8c2.py <tree> <outdir>"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
HERE = Path(__file__).resolve().parent
SCR = Path(tempfile.gettempdir()) / ("v8c2k-" + time.strftime("%H%M%S"))
WWW, HOME, FILES, LOG = SCR / "www", SCR / "home", SCR / "files", OUT / "probe.jsonl"
PORT, WEB = 9346, 8796
assert PORT not in {9222, 9333, 9334, 9335, 9336, 9337, 9338, 9339, 9341, 9343, 9345}
shutil.copytree(ROOT / "stealth-check/www", WWW)
for p in ("upload4.html", "upload5.html", "upframe.html", "upframes.html"):
    shutil.copy(HERE / p, WWW)
HOME.mkdir(parents=True); FILES.mkdir(); OUT.mkdir(parents=True, exist_ok=True); LOG.write_text("")
TR = (OUT / "transcript.txt").open("w")
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_") and k != "VIRTUAL_ENV"}
ENV.update(ABX_HOME=str(HOME), ABX_PROFILE=str(SCR / "profile"), ABX_PORT=str(PORT), ABX_PACE="0", ABX_AGENT="v8c2")
BASE = f"http://127.0.0.1:{WEB}"

def abx(*a):
    t = time.time(); p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], capture_output=True, text=True, env=ENV, timeout=120)
    TR.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time()-t:.2f}s]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n"); TR.flush()
    return p

def ref(s, role, name):  # accepts the `= "value"` snapshots print since #105 and frame refs (f1e5) since #9
    m = re.search(rf'^\s*- {role} "{re.escape(name)}"(?: [^\n\[]*)? \[((?:f\d+)?e\d+)\]', s, re.M); return m.group(1) if m else None

def up(tag, wait=3):
    time.sleep(wait)
    ls = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    ls = [l for l in ls if l.get("tag") == tag]
    if not ls: return None
    pid = max(ls, key=lambda l: l["wall"])["pid"]
    return max((l for l in ls if l["pid"] == pid), key=lambda l: l["wall"])

def res(p): return [p.returncode, p.stdout.strip().splitlines()[:3], p.stderr.strip()[-200:]]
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
        try: urllib.request.urlopen(BASE + "/upload4.html", timeout=0.5); break
        except OSError: time.sleep(0.1)
    a = FILES / "a.txt"; a.write_text("AAA\n")

    def fresh(page, tag):
        abx("open", f"{BASE}/{page}?tag={tag}"); return abx("snapshot").stdout

    out = []
    for i in range(8):
        s = fresh("upload4.html", f"k{i}")
        out.append([res(abx("click", ref(s, "button", "Upload photo") or "e0"))[1][:1],
                    res(abx("click", ref(s, "button", "Target visible") or "e0"))[1][:1]])
    report("K1/K4 x8 click Upload photo / Target visible", out)
    report("K events (expect none)", [events(f"k{i}")["up"] for i in (0, 7)])
finally:
    for sig in ("-TERM", "-9"):
        subprocess.run(["pkill", sig, "-f", f"user-data-dir={SCR}"], capture_output=True); time.sleep(1)
    srv.terminate()
