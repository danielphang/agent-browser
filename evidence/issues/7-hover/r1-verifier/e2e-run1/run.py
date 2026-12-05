"""Verifier e2e for #7 on a throwaway Chrome (:9335, scratch profile) + local server :8781. Usage: run.py <outdir>"""
import json, os, re, subprocess, sys, time
from pathlib import Path
S = Path(__file__).parent; OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
WT = Path("/Users/dphang/dev/agent-browser-wt/issue-7")
LOG = OUT / "probe.jsonl"; LOG.write_text("")
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(S / "profile"), ABX_HOME=str(S / "home"), ABX_PACE="0", ABX_AGENT="v7")
BASE = "http://127.0.0.1:8781"
srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(S / "www"), str(LOG), "8781"])
T = open(OUT / "transcript.txt", "w")
def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(WT / "abx"), "abx", *a], env=ENV, capture_output=True, text=True, cwd=WT, timeout=120)
    T.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{('stderr: ' + p.stderr) if p.stderr else ''}\n"); T.flush()
    return p
def ref(out, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}"[^\n]*\[(e\d+)\]', out, re.M)
    return m.group(1) if m else None
def pagelog(p):
    m = re.search(r"log:[^\n]*", p.stdout); return m.group(0) if m else ""
R = []
def check(name, ok, detail): R.append({"name": name, "ok": bool(ok), "detail": detail}); T.write(f"### {'PASS' if ok else 'FAIL'} {name} -- {detail}\n\n"); T.flush()
try:
    time.sleep(0.5)
    abx("open", BASE + "/vhover.html?tag=v")
    s0 = abx("snapshot"); T.write("(refs) " + json.dumps({k: ref(s0.stdout, "button", k) for k in ["Delayed", "Ghost", "Under shield", "Far menu"]}) + "\n")
    # 1 hover-intent menu (opens 700 ms after mouseenter)
    h = abx("hover", ref(s0.stdout, "button", "Delayed")); s1 = abx("snapshot"); t1 = abx("text")
    check("hover: delayed (700ms intent) menu item in snapshot after hover", h.returncode == 0 and "Late item" in s1.stdout, f"hover exit={h.returncode} late_in_snapshot={'Late item' in s1.stdout}")
    check("hover: no mousedown/mouseup/click/contextmenu during hover; enter/over events trusted", h.returncode == 0 and not re.search(r"(mousedown|mouseup|click|pointerdown|contextmenu)", pagelog(t1)) and "!" not in pagelog(t1) and "mouseenter:intent" in pagelog(t1), pagelog(t1))
    # 2 hidden element refused
    s2 = abx("snapshot", "--all"); g = ref(s2.stdout, "button", "Ghost")
    h = abx("hover", g or "e0")
    check("hover: visibility:hidden element refused (exit 1, not clickable (hidden))", g and h.returncode == 1 and "not clickable (hidden)" in h.stdout + h.stderr, f"ref={g} exit={h.returncode} out={h.stdout.strip()[:120]!r} err={h.stderr.strip()[:120]!r}")
    # 3 covered element refused
    s3 = abx("snapshot"); u = ref(s3.stdout, "button", "Under shield")
    h = abx("hover", u or "e0")
    check("hover: covered element refused (not clickable (covered by ...))", u and h.returncode == 1 and "covered by" in h.stdout + h.stderr, f"ref={u} exit={h.returncode} out={h.stdout.strip()[:120]!r}")
    # 4 display:none menu item (via snapshot --all) refused
    s4 = abx("snapshot", "--all"); fi = ref(s4.stdout, "menuitem", "Far item")
    h = abx("hover", fi or "e0")
    check("hover: display:none menu item (from snapshot --all) refused, or not listed", (fi is None) or (h.returncode == 1 and "hidden" in h.stdout + h.stderr), f"ref={fi} exit={h.returncode} out={h.stdout.strip()[:120]!r}")
    # 5 far menu: wheel-scroll into view, no script scroll; then click item
    s5 = abx("snapshot"); fm = ref(s5.stdout, "button", "Far menu")
    h = abx("hover", fm or "e0"); s6 = abx("snapshot"); it = ref(s6.stdout, "menuitem", "Far item")
    c = abx("click", it or "e0"); t6 = abx("text")
    time.sleep(1.5)
    last = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip() and '"tag": "v"' in l.replace('"tag":"v"', '"tag": "v"')]
    x = last[-1]["x"] if last else {}
    check("hover: far menu wheel-scrolled into view (no script scroll), item listed, click lands", h.returncode == 0 and it and c.returncode == 0 and "CHOSEN=far-a" in pagelog(t6) and x.get("scrollNoWheel") == 0 and x.get("wheels", 0) > 0,
          f"hover exit={h.returncode} item={it} click exit={c.returncode} chosen={'CHOSEN=far-a' in pagelog(t6)} wheels={x.get('wheels')} scrollNoWheel={x.get('scrollNoWheel')} zeroMoves={x.get('zeroMoves')} untrusted={last[-1].get('untrustedInput') if last else None} cdpEver={last[-1].get('cdpEver') if last else None} webdriver={last[-1].get('webdriver') if last else None}")
    # 6 stale ref refused (navigated since snapshot)
    abx("open", BASE + "/hover.html?tag=stale")
    h = abx("hover", fm or "e1")
    check("hover: stale ref after navigation refused", h.returncode == 1 and "stale ref" in h.stdout + h.stderr, f"exit={h.returncode} out={h.stdout.strip()[:100]!r}")
    # 7 usage errors exit 2
    for a in (["hover"], ["hover", "300,200"], ["hover", "foo"]):
        h = abx(*a); check(f"hover usage error: abx {' '.join(a)} -> exit 2", h.returncode == 2, f"exit={h.returncode} err={h.stderr.strip()[-120:]!r}")
    # 8 repeated trials: CSS :hover menu, hover Products then click Laptops/Phones (path must stay inside the menu)
    N = int(os.environ.get("TRIALS", "12")); ok = 0; fails = []
    for i in range(N):
        abx("open", BASE + f"/hover.html?tag=trial{i}")
        a = abx("snapshot"); h = abx("hover", ref(a.stdout, "button", "Products") or "e0")
        b = abx("snapshot"); name = ["Laptops", "Phones"][i % 2]; r = ref(b.stdout, "menuitem", name)
        c = abx("click", r or "e0"); t = abx("text")
        want = "chosen: css-" + name.lower()
        good = h.returncode == 0 and r and c.returncode == 0 and want in t.stdout
        ok += bool(good)
        if not good: fails.append({"i": i, "item": name, "hover": h.returncode, "ref": r, "click": c.returncode, "click_out": c.stdout.strip()[:120], "chosen": re.findall(r"chosen: \S+", t.stdout)})
    check(f"hover: CSS menu hover->snapshot->click item, {N} trials", ok == N, f"{ok}/{N} ok; fails={fails}")
finally:
    T.close(); srv.terminate()
    subprocess.run(["pkill", "-f", str(S / "profile")])
    (OUT / "results.json").write_text(json.dumps(R, indent=1))
    print("\n".join(f"{'PASS' if r['ok'] else 'FAIL'} {r['name']} -- {r['detail']}" for r in R))
