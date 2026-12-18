#!/usr/bin/env python3
"""c2-verifier #8 (burn-down loop 3, round 4): re-check V3-1/V3-2/rebase fixes and run the same reproduction on main and
the branch. Throwaway Chrome (port 9346, web 8796), local pages only (stealth-check/www + this folder's pages).
usage: uv run --project abx python verify8c2.py <tree> <outdir>"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
HERE = Path(__file__).resolve().parent
SCR = Path(tempfile.gettempdir()) / ("v8c2-" + time.strftime("%H%M%S"))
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

    s = fresh("upload4.html", "k"); report("K0 snapshot", s)
    # click regression (shared by main and branch): the see-through widget, hidden and covered inputs
    report("K1 click overlay button (main: refused covered)", res(abx("click", ref(s, "button", "Upload photo") or "e0")))
    report("K2 click overlay input (main: refused hidden)", res(abx("click", ref(s, "button", "Photo overlay") or "e0")))
    report("K3 click Ghost section input (main: refused hidden)", res(abx("click", ref(s, "button", "Ghost section") or "e0")))
    report("K4 click Target visible under decoy (main: refused covered)", res(abx("click", ref(s, "button", "Target visible") or "e0")))
    report("K page events (expect none)", events("k"))
    # click regression in iframes (#9) with the branch's rebased Tab/frame code
    abx("open", f"{BASE}/frames.html?tag=fr")
    for _ in range(10):
        s = abx("snapshot").stdout
        if ref(s, "button", "same frame button") and ref(s, "button", "cross frame button"): break
        time.sleep(0.5)
    report("KF click same/cross iframe buttons", [res(abx("click", ref(s, "button", f"{k} frame button") or "e0")) for k in ("same", "cross")])
    after = abx("snapshot").stdout
    report("KF after (expect `same clicked trusted=true` and `cross clicked trusted=true`)",
           ["same clicked trusted=true" in after, "cross clicked trusted=true" in after])

    # V3-1: visible file input with a transparent file input over it
    s = fresh("upload4.html", "e"); report("E upload Target visible under #decoy (V3-1)", res(abx("upload", ref(s, "button", "Target visible") or "e0", str(a))))
    report("E page events (expect none)", events("e"))
    # V3-2: file input inside an opacity:0 section
    s = fresh("upload4.html", "d"); report("D upload Ghost section (V3-2)", res(abx("upload", ref(s, "button", "Ghost section") or "e0", str(a))))
    report("D page events (expect none)", events("d"))
    # the R1 widget must still work after the V3-1 change (button and input refs)
    s = fresh("upload4.html", "a"); report("A upload via Upload photo button (R1 widget)", res(abx("upload", ref(s, "button", "Upload photo") or "e0", str(a))))
    report("A page events (expect click/input/change on overlay with a.txt)", events("a"))
    s = fresh("upload4.html", "a2"); report("A2 upload via Photo overlay input ref", res(abx("upload", ref(s, "button", "Photo overlay") or "e0", str(a))))
    report("A2 page events", events("a2"))
    s = fresh("upload4.html", "dc"); report("DC upload the Decoy itself (top transparent input)", res(abx("upload", ref(s, "button", "Decoy") or "e0", str(a))))
    report("DC page events (expect decoy)", events("dc"))
    # new: a label wrapping its own input, with another transparent file input over the label
    s = fresh("upload5.html", "l"); report("L0 snapshot", s)
    report("L upload via Own input ref (label under decoy2)", res(abx("upload", ref(s, "button", "Own input") or "e0", str(a))))
    report("L page events", events("l"))
    lb = re.search(r'^\s*- (?:LabelText|StaticText) "Own label text" \[(e\d+)\]', s, re.M)
    s = fresh("upload5.html", "l2")
    lb = re.search(r'^\s*- (?:LabelText|StaticText|generic) "Own label text"[^\[]*\[(e\d+)\]', s, re.M)
    report("L2 upload via the label text ref", res(abx("upload", lb.group(1) if lb else "e0", str(a))))
    report("L2 page events", events("l2"))
    # rebase: upload through the ref's frame
    abx("open", f"{BASE}/upframes.html?tag=uf")
    for _ in range(10):
        s = abx("snapshot").stdout
        if ref(s, "button", "same frame file") and ref(s, "button", "cross frame file"): break
        time.sleep(0.5)
    report("UF0 snapshot", s)
    report("UF1 upload into same-origin iframe input", res(abx("upload", ref(s, "button", "same frame file") or "e0", str(a))))
    report("UF2 upload into cross-site iframe input (expect refusal before any click)", res(abx("upload", ref(s, "button", "cross frame file") or "e0", str(a))))
    after = abx("snapshot").stdout
    report("UF after", [l for l in after.splitlines() if " got " in l or "nothing received" in l])
    s = fresh("upload4.html", "snap"); abx("screenshot", str(OUT / "upload4.png"))
finally:
    for sig in ("-TERM", "-9"):
        subprocess.run(["pkill", sig, "-f", f"user-data-dir={SCR}"], capture_output=True); time.sleep(1)
    srv.terminate()
