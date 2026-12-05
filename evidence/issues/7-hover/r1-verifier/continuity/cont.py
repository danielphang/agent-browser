"""Pointer continuity after hover: state mouse == hover end; next command's first mousemove starts next to it."""
import json, os, re, subprocess, sys, time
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
mouse = lambda: json.loads((S / "home/agents/v7.json").read_text()).get("mouse")
try:
    time.sleep(0.5)
    abx("open", "http://127.0.0.1:8781/hover.html?tag=c1"); a = abx("snapshot")
    h = abx("hover", ref(a.stdout, "button", "Products")); m_h = mouse()
    abx("open", "http://127.0.0.1:8781/hover.html?tag=c2"); m_o = mouse(); b = abx("snapshot")
    c = abx("click", ref(b.stdout, "button", "Account")); time.sleep(1.5)
    rows = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    c2 = [r for r in rows if r["tag"] == "c2"][-1]["x"]
    fm = c2["firstMove"]; d = ((fm[0] - m_h[0]) ** 2 + (fm[1] - m_h[1]) ** 2) ** 0.5
    print(f"hover exit={h.returncode} state.mouse after hover={m_h} after open={m_o}; next page's first mousemove={fm}; distance={d:.1f}px; click={c2['clicks']}")
    print("PASS" if h.returncode == 0 and m_h == m_o and d < 25 else "FAIL", "pointer continuity after hover (first move of next command within 25 px of hover end)")
finally:
    T.close(); srv.terminate(); subprocess.run(["pkill", "-f", str(S / "profile")])
