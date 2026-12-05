"""r3 coder: R2V1 nested flyout repro/fix check (trimmed from r2-verifier/e2e/run.py, part B only, N trials).
Throwaway Chrome on :9335, scratch profile, local server only. Usage: run.py <scratch dir> <label> [N]"""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).parent; WT = Path("/Users/dphang/dev/agent-browser-wt/issue-7")
SCR = Path(sys.argv[1]); LABEL = sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 8
shutil.rmtree(SCR, ignore_errors=True); (SCR / "www").mkdir(parents=True)
for f in (HERE / "www").iterdir(): shutil.copy(f, SCR / "www")
shutil.copy(WT / "stealth-check/www/probe.js", SCR / "www")
LOG = HERE / f"probe-{LABEL}.jsonl"; LOG.write_text("")
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0", ABX_AGENT="c7r3")
BASE = "http://127.0.0.1:8792"
srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(SCR / "www"), str(LOG), "8792"])
T = open(HERE / f"transcript-{LABEL}.txt", "w"); RES = []
def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(WT / "abx"), "abx", *a], env=ENV, capture_output=True, text=True, cwd=WT, timeout=120)
    T.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}\n"); T.flush(); return p
def ref(out, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}"[^\n]*\[(e\d+)\]', out, re.M); return m.group(1) if m else None
def chosen(): return re.findall(r"chosen: \S+", abx("text").stdout)
def l1(p): return ((p.stdout.splitlines() or [""])[0] + " " + " ".join(p.stderr.strip().splitlines()[-1:])).strip()
try:
    time.sleep(0.5)
    for i in range(N):
        abx("open", f"{BASE}/vnested.html?tag={LABEL}{i}"); a = abx("snapshot")
        h = abx("hover", ref(a.stdout, "button", "Catalog") or "e0"); b = abx("snapshot")
        h2 = abx("hover", ref(b.stdout, "menuitem", "More options") or "e0"); b2 = abx("snapshot")
        c = abx("click", ref(b2.stdout, "menuitem", "Deep two") or "e0")
        for _ in range(3 if "retry" in LABEL else 0):  # SKILL.md recovery for `covered by`: hover each level again, snapshot, click
            if c.returncode == 0 or "covered by" not in l1(c): break
            a = abx("snapshot"); abx("hover", ref(a.stdout, "button", "Catalog") or "e0"); b = abx("snapshot")
            abx("hover", ref(b.stdout, "menuitem", "More options") or "e0"); b2 = abx("snapshot")
            c = abx("click", ref(b2.stdout, "menuitem", "Deep two") or "e0")
        ch = chosen()
        landed = ch == ["chosen: n-deep2"]
        # the property R2V1 asks for: exit 0 <=> the click landed on Deep two; a miss must be a refusal, never 'ok'
        honest = (c.returncode == 0) == landed and (c.returncode == 0 or "not clickable" in l1(c))
        RES.append({"trial": i, "hover": h.returncode, "hover2": h2.returncode, "click": c.returncode, "out": l1(c), "chosen": ch, "landed": landed, "honest": honest})
        print(("HONEST " if honest else "SILENT-MISCLICK ") + json.dumps(RES[-1]), flush=True)
finally:
    T.close(); srv.terminate(); subprocess.run(["pkill", "-f", str(SCR / "profile")])
    (HERE / f"results-{LABEL}.json").write_text(json.dumps(RES, indent=1))
    print(f"summary {LABEL}: trials={len(RES)} landed={sum(r['landed'] for r in RES)} silent_misclicks={sum(not r['honest'] for r in RES)}")
