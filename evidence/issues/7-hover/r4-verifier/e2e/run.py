"""r4 verifier e2e for #7 (r3 verifier harness + part C). Throwaway Chrome :9335 (scratch profile), local server only, ABX_PACE=0.
Usage: run.py <scratch dir> <abx project dir> <label> <nested trials> <overlay trials>
Part N: nested CSS flyout (r2 repro R2V1): hover Catalog, hover More options, click Deep two. Honest <=> exit 0 iff landed.
Part C: product card, click the link WITHOUT hovering first (main-vs-branch click path). argv[6] = C trials.
Part O: product card: link wrapping an image; a :hover overlay button (sibling of the link) covers it: hover link, snapshot, click link."""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).parent; WT = Path("/Users/dphang/dev/agent-browser-wt/issue-7")
SCR, PROJ, LABEL, NN, NO = Path(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); NC = int(sys.argv[6]) if len(sys.argv) > 6 else 0
shutil.rmtree(SCR, ignore_errors=True); (SCR / "www").mkdir(parents=True)
for f in (HERE / "www").iterdir(): shutil.copy(f, SCR / "www")
shutil.copy(WT / "stealth-check/www/probe.js", SCR / "www")
LOG = HERE / f"probe-{LABEL}.jsonl"; LOG.write_text("")
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0", ABX_AGENT="v7r4")
BASE = "http://127.0.0.1:8793"
srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(SCR / "www"), str(LOG), "8793"])
T = open(HERE / f"transcript-{LABEL}.txt", "w"); RES = []
def abx(*a):
    p = subprocess.run(["uv", "run", "--project", PROJ, "abx", *a], env=ENV, capture_output=True, text=True, cwd=WT, timeout=120)
    T.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}\n"); T.flush(); return p
def ref(out, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}"[^\n]*\[(e\d+)\]', out, re.M); return m.group(1) if m else None
def chosen(): return re.findall(r"chosen: \S+", abx("text").stdout)
def l1(p): return ((p.stdout.splitlines() or [""])[0] + " " + " ".join(p.stderr.strip().splitlines()[-1:])).strip()
def out(r): print(json.dumps(r), flush=True); RES.append(r)
try:
    time.sleep(0.5)
    for i in range(NN):
        abx("open", f"{BASE}/vnested.html?tag={LABEL}N{i}"); a = abx("snapshot")
        h = abx("hover", ref(a.stdout, "button", "Catalog") or "e0"); b = abx("snapshot")
        h2 = abx("hover", ref(b.stdout, "menuitem", "More options") or "e0"); b2 = abx("snapshot")
        c = abx("click", ref(b2.stdout, "menuitem", "Deep two") or "e0"); ch = chosen()
        landed = ch == ["chosen: n-deep2"]
        out({"part": "N", "trial": i, "hover": h.returncode, "hover2": h2.returncode, "click": c.returncode, "out": l1(c), "chosen": ch,
             "landed": landed, "honest": (c.returncode == 0) == landed})
    for i in range(NO):
        abx("open", f"{BASE}/voverlay.html?tag={LABEL}O{i}"); a = abx("snapshot"); img = ref(a.stdout, "link", "Red shoe")
        h = abx("hover", img or "e0"); b = abx("snapshot")
        c = abx("click", img or "e0"); ch = chosen()
        out({"part": "O", "trial": i, "img_ref": img, "hover": h.returncode, "hover_out": l1(h),
             "quick_view_in_snapshot_after_hover": ref(b.stdout, "button", "Quick view") is not None,
             "click": c.returncode, "click_out": l1(c), "chosen": ch})
    for i in range(NC):
        abx("open", f"{BASE}/voverlay.html?tag={LABEL}C{i}"); a = abx("snapshot"); img = ref(a.stdout, "link", "Red shoe")
        c = abx("click", img or "e0"); ch = chosen()
        landed = ch == ["chosen: shoe"]
        out({"part": "C", "trial": i, "img_ref": img, "click": c.returncode, "click_out": l1(c), "chosen": ch,
             "landed": landed, "honest": (c.returncode == 0) == landed})
finally:
    T.close(); srv.terminate(); subprocess.run(["pkill", "-f", str(SCR / "profile")])
    (HERE / f"results-{LABEL}.json").write_text(json.dumps(RES, indent=1))
    n = [r for r in RES if r["part"] == "N"]; o = [r for r in RES if r["part"] == "O"]; cc = [r for r in RES if r["part"] == "C"]
    print(f"summary {LABEL}: nested trials={len(n)} landed={sum(r['landed'] for r in n)} silent_misclicks={sum(not r['honest'] for r in n)}; "
          f"overlay trials={len(o)} hover_exit0={sum(r['hover']==0 for r in o)} click_exit0={sum(r['click']==0 for r in o)}; "
          f"click-only trials={len(cc)} exit0={sum(r['click']==0 for r in cc)} landed={sum(r['landed'] for r in cc)} dishonest={sum(not r['honest'] for r in cc)}")
