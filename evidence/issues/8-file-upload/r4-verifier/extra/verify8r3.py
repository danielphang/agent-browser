#!/usr/bin/env python3
"""r3-verifier #8: edges of the r3 file_ok relaxation + `click` regression, throwaway Chrome (port 9345, web 8795),
local pages only. usage: uv run --project abx python verify8r3.py <worktree> <outdir>"""
import json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path
ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
SCR = Path("/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v8r3-" + time.strftime("%H%M%S"))
WWW, HOME, FILES, LOG = SCR / "www", SCR / "home", SCR / "files", OUT / "probe.jsonl"
PORT, WEB = 9345, 8795
assert PORT not in {9222, 9333, 9334, 9335, 9336, 9337, 9338, 9339, 9341, 9343}
shutil.copytree(ROOT / "stealth-check/www", WWW); shutil.copy(Path(__file__).parent / "upload4.html", WWW)
HOME.mkdir(parents=True); FILES.mkdir(); OUT.mkdir(parents=True, exist_ok=True); LOG.write_text("")
TR = (OUT / "transcript.txt").open("w")
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
ENV.update(ABX_HOME=str(HOME), ABX_PROFILE=str(SCR / "profile"), ABX_PORT=str(PORT), ABX_PACE="0", ABX_AGENT="v8r3")
BASE = f"http://127.0.0.1:{WEB}"

def abx(*a):
    t = time.time(); p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], capture_output=True, text=True, env=ENV, timeout=120)
    TR.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time()-t:.2f}s]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n"); TR.flush()
    return p

def ref(s, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}" \[(e\d+)\]', s, re.M); return m.group(1) if m else None

def up(tag, wait=3):
    time.sleep(wait)
    ls = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    ls = [l for l in ls if l.get("tag") == tag]
    if not ls: return None
    pid = max(ls, key=lambda l: l["wall"])["pid"]
    return max((l for l in ls if l["pid"] == pid), key=lambda l: l["wall"])

def res(p): return [p.returncode, p.stdout.strip(), p.stderr.strip()[-300:]]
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

    def fresh(tag):
        abx("open", f"{BASE}/upload4.html?tag={tag}"); s = abx("snapshot").stdout; return s

    s = fresh("k"); report("K0 snapshot", s)
    # K1/K2 regression: `click` (not upload) must still refuse the see-through overlay widget (click unchanged)
    report("K1 click on overlay button (expect refusal)", res(abx("click", ref(s, "button", "Upload photo") or "e0")))
    report("K2 click on overlay input (expect refusal hidden)", res(abx("click", ref(s, "button", "Photo overlay") or "e0")))
    report("K1-K2 page events (expect none)", events("k"))

    s = fresh("a"); report("A overlay button upload", res(abx("upload", ref(s, "button", "Upload photo") or "e0", str(a))))
    report("A page events", events("a"))
    s = fresh("b"); report("B faint (opacity .05) overlay via button", res(abx("upload", ref(s, "button", "Faint upload") or "e0", str(a))))
    report("B page events", events("b"))
    s = fresh("c"); report("C lone opacity:0 input covering nothing", res(abx("upload", ref(s, "button", "Lone invisible") or "e0", str(a))))
    report("C page events", events("c"))
    s = fresh("d"); report("D file input inside an opacity:0 section", res(abx("upload", ref(s, "button", "Ghost section") or "e0", str(a))))
    report("D page events", events("d"))
    report("D click (not upload) same input (expect refusal hidden)", res(abx("click", ref(s, "button", "Ghost section") or "e0")))
    s = fresh("e"); report("E upload into visible #target with transparent #decoy over it", res(abx("upload", ref(s, "button", "Target visible") or "e0", str(a))))
    report("E page events (which input got the file?)", events("e"))
    # F: transparent input covers the left half of a do-nothing button: outcome depends on the random click point
    out = []
    for i in range(6):
        s = fresh(f"f{i}"); p = abx("upload", ref(s, "button", "Half covered") or "e0", str(a)); out.append(res(p)[:2])
    report("F half-covered button, 6 runs", out)
    s = fresh("snap"); abx("screenshot", str(OUT / "upload4.png"))
finally:
    for sig in ("-TERM", "-9"):
        subprocess.run(["pkill", sig, "-f", f"user-data-dir={SCR}"], capture_output=True); time.sleep(1)
    srv.terminate()
