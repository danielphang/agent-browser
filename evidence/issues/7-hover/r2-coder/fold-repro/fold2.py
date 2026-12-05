"""Workaround: scroll the menu up first (abx scroll down 500), then hover and click the last item."""
import os, re, subprocess, sys, time
from pathlib import Path
S = Path(__file__).parent; OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
WT = Path("/Users/dphang/dev/agent-browser-wt/issue-7"); LOG = OUT / "probe.jsonl"; LOG.write_text("")
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(S / "profile"), ABX_HOME=str(S / "home"), ABX_PACE="0", ABX_AGENT="v7")
srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(S / "www"), str(LOG), "8781"])
T = open(OUT / "transcript.txt", "w")
def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(WT / "abx"), "abx", *a], env=ENV, capture_output=True, text=True, cwd=WT, timeout=120)
    T.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}\n"); T.flush(); return p
def ref(out, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}"[^\n]*\[(e\d+)\]', out, re.M); return m.group(1) if m else None
try:
    time.sleep(0.5)
    for i in range(2):
        abx("open", f"http://127.0.0.1:8781/vfold.html?tag=fw{i}"); abx("scroll", "down", "500"); a = abx("snapshot")
        h = abx("hover", ref(a.stdout, "button", "Fold menu")); b = abx("snapshot")
        c = abx("click", ref(b.stdout, "menuitem", "Fold C") or "e0"); t = abx("text")
        print(f"trial {i}: hover exit={h.returncode} FoldC listed={ref(b.stdout, 'menuitem', 'Fold C')} click exit={c.returncode} "
              f"click line1={c.stdout.splitlines()[0] if c.stdout else ''!r} {re.findall(r'chosen: \S+', t.stdout)}")
finally:
    T.close(); srv.terminate(); subprocess.run(["pkill", "-f", str(S / "profile")])
