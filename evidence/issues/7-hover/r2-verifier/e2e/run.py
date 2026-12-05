"""r2 verifier e2e for #7: V1 recipe as an agent meets it (fail first, then SKILL.md literally), nested flyout,
hover.html stealth probe, V2 usage messages. Throwaway Chrome on :9335, scratch profile, local server only."""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).parent; WT = Path("/Users/dphang/dev/agent-browser-wt/issue-7")
SCR = Path(sys.argv[1]); shutil.rmtree(SCR, ignore_errors=True); (SCR / "www").mkdir(parents=True)
for f in (HERE / "www").iterdir(): shutil.copy(f, SCR / "www")
for f in ("probe.js", "hover.html"): shutil.copy(WT / "stealth-check/www" / f, SCR / "www")
LOG = HERE / "probe.jsonl"; LOG.write_text("")
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0", ABX_AGENT="v7r2")
BASE = "http://127.0.0.1:8791"
srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(SCR / "www"), str(LOG), "8791"])
T = open(HERE / "transcript.txt", "w"); RES = []
def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(WT / "abx"), "abx", *a], env=ENV, capture_output=True, text=True, cwd=WT, timeout=120)
    T.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}\n"); T.flush(); return p
def ref(out, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}"[^\n]*\[(e\d+)\]', out, re.M); return m.group(1) if m else None
def chosen(): return re.findall(r"chosen: \S+", abx("text").stdout)
def res(name, ok, detail): RES.append({"check": name, "ok": bool(ok), "detail": detail}); print(("PASS " if ok else "FAIL ") + name + " -- " + detail, flush=True)
def l1(p): return (p.stdout.splitlines() or [""])[0] + (p.stderr.strip().splitlines()[-1] if p.returncode == 2 else "")
try:
    time.sleep(0.5)
    # A. V1 as an agent meets it: hover, click fails, then SKILL.md recipe literally (`abx scroll down`, default px)
    for i in range(3):
        abx("open", f"{BASE}/vfold.html?tag=r2fold{i}"); a = abx("snapshot")
        h = abx("hover", ref(a.stdout, "button", "Fold menu") or "e0"); b = abx("snapshot")
        c = abx("click", ref(b.stdout, "menuitem", "Fold C") or "e0")
        first = f"hover={h.returncode} listed={ref(b.stdout, 'menuitem', 'Fold C')} click={c.returncode} {l1(c)!r} {chosen()}"
        s = abx("scroll", "down"); a2 = abx("snapshot")
        h2 = abx("hover", ref(a2.stdout, "button", "Fold menu") or "e0"); b2 = abx("snapshot")
        c2 = abx("click", ref(b2.stdout, "menuitem", "Fold C") or "e0"); ch = chosen()
        res(f"A{i} below-fold menu: first click refused, then SKILL.md recipe (scroll down, hover, snapshot, click) lands",
            c.returncode == 1 and "hidden" in l1(c) and s.returncode == 0 and h2.returncode == 0 and c2.returncode == 0 and ch == ["chosen: fold-c"],
            f"first: {first} | recipe: scroll={s.returncode} hover={h2.returncode} listed={ref(b2.stdout, 'menuitem', 'Fold C')} click={c2.returncode} {l1(c2)!r} {ch}")
    # B. nested flyout: hover top, hover 'More options', click 'Deep two'
    for i in range(5):
        abx("open", f"{BASE}/vnested.html?tag=r2nest{i}"); a = abx("snapshot")
        h = abx("hover", ref(a.stdout, "button", "Catalog") or "e0"); b = abx("snapshot")
        h2 = abx("hover", ref(b.stdout, "menuitem", "More options") or "e0"); b2 = abx("snapshot")
        c = abx("click", ref(b2.stdout, "menuitem", "Deep two") or "e0"); ch = chosen()
        res(f"B{i} nested flyout: hover Catalog, hover More options, click Deep two",
            h.returncode == 0 and h2.returncode == 0 and c.returncode == 0 and ch == ["chosen: n-deep2"],
            f"hover={h.returncode} hover2={h2.returncode} {l1(h2)!r} deep2 listed={ref(b2.stdout, 'menuitem', 'Deep two')} click={c.returncode} {l1(c)!r} {ch}")
    # C. hover.html: hover alone emits no press; probe clean at the end
    n0 = len(LOG.read_text().splitlines())
    abx("open", f"{BASE}/hover.html?tag=r2stealth"); a = abx("snapshot")
    h = abx("hover", ref(a.stdout, "button", "Account") or "e0"); b = abx("snapshot"); time.sleep(1.5)
    lines = [json.loads(x) for x in LOG.read_text().splitlines()[n0:] if x.strip().startswith("{")]
    tagged = [x for x in lines if "r2stealth" in json.dumps(x)]
    last = tagged[-1] if tagged else {}
    ev = last.get("ev", "")
    res("C hover on JS menu: items listed, no mousedown/mouseup/click/keydown (probe inputs=0, ev only 'm'), webdriver false, cdpEver false, untrusted false",
        h.returncode == 0 and ref(b.stdout, "menuitem", "Sign out") and last.get("inputs") == 0 and set(ev) <= {"m"} and "m" in ev
        and last.get("webdriver") is False and last.get("cdpEver") is False and last.get("untrustedInput") is False,
        f"hover={h.returncode} signout={ref(b.stdout, 'menuitem', 'Sign out')} probe_lines={len(tagged)} inputs={last.get('inputs')} ev={ev!r} "
        f"webdriver={last.get('webdriver')} cdpEver={last.get('cdpEver')} untrusted={last.get('untrustedInput')} clicks={len((last.get('x') or {}).get('clicks', []))}")
    # D. V2 usage messages (exit 2, nothing touched)
    for args, want in [(("hover", "foo"), "expected a ref like e12, got 'foo'"), (("hover", "300,200"), "expected a ref like e12, got '300,200'"),
                       (("hover", "E5"), "expected a ref like e12"), (("hover", "e"), "expected a ref like e12"), (("hover",), "required"),
                       (("type", "foo", "x"), "expected a ref like e12, got 'foo'"), (("click", "foo"), "or a point like 300,200")]:
        p = abx(*args)
        res(f"D usage: abx {' '.join(args)} -> exit 2", p.returncode == 2 and want in p.stderr, f"exit={p.returncode} {p.stderr.strip().splitlines()[-1]!r}")
finally:
    T.close(); srv.terminate(); subprocess.run(["pkill", "-f", str(SCR / "profile")])
    (HERE / "results.json").write_text(json.dumps(RES, indent=1))
