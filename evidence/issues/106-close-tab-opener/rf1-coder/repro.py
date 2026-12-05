"""#106 rf1 coder reproduction of V106-1: real `abx` (given project dir) on local pages, throwaway Chrome :9335.
LG1: adopted tab with a leave guard, never clicked (no user activation) -> back: beforeunload must run, tab closes.
LG2: same, after a click on it (user activation) -> back: Chrome shows "Leave site?"; abx must not report it closed.
usage: python repro.py <abx-project-dir> <www-dir> <out-dir>"""
import json, os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ABX, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
PORT, WEB = 9335, 8772
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.mkdtemp(prefix="rf106-"))
LOG = RUN / "probe.jsonl"; LOG.touch()
T = (OUT / "transcript.txt").open("w")
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"),
           ABX_PACE="0")
def abx(agent, *a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=dict(ENV, ABX_AGENT=agent),
                       capture_output=True, text=True, timeout=120)
    T.write(f"$ ABX_AGENT={agent} abx {' '.join(a)}\n[exit {p.returncode}] [{time.time()-t0:.2f}s]\n--- stdout\n"
            f"{p.stdout}--- stderr\n{p.stderr}\n"); T.flush()
    return p.returncode, p.stdout, time.time() - t0
def pages():
    ps = [t["url"] for t in json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())
          if t["type"] == "page"]
    T.write(f"# /json/list pages: {ps}\n"); T.flush()
    return ps
def note(s):
    T.write(f"# {s}\n"); T.flush(); print(s, flush=True)
def ref(out, role, name):
    for ln in out.splitlines():
        m = re.match(r'^\s*- (\S+) "(.*?)".*\[(e\d+)\]', ln)
        if m and m.group(1) == role and m.group(2) == name:
            return m.group(3)
    return "e0"
def events(since):
    rows = []
    for ln in LOG.read_text().splitlines()[since:]:
        try: rows.append(json.loads(ln).get("ev"))
        except ValueError: pass
    return [e for e in rows if e]
res = {}
srv = subprocess.Popen([sys.executable, str(ABX.parent / "stealth-check" / "server.py"), str(WWW), str(LOG), str(WEB)])
try:
    time.sleep(1)
    for case, arm in (("LG1", False), ("LG2", True)):
        a = case.lower()
        abx(a, "open", f"{BASE}/tabs.html"); _, s, _ = abx(a, "snapshot")
        abx(a, "click", ref(s, "link", "Open leave guard")); _, s, _ = abx(a, "snapshot")
        if arm:
            abx(a, "click", ref(s, "button", "Arm"))
        n = len(LOG.read_text().splitlines())
        code, out, secs = abx(a, "back"); time.sleep(1.5)
        still = any("leaveguard" in u for u in pages())
        ev = events(n)
        res[case] = {"armed": arm, "back_exit": code, "back_out": out, "back_secs": round(secs, 2),
                     "leaveguard_tab_still_open": still, "events_after_back": ev}
        note(f"{case} armed={arm} back exit={code} ({secs:.1f}s) out={out!r} tab still open={still} events={ev}")
        nc, nout, _ = abx(a, "snapshot")
        res[case]["next_snapshot"] = {"exit": nc, "head": nout.splitlines()[:2]}
        note(f"{case} next snapshot exit={nc} head={nout.splitlines()[:2]!r}")
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", str(RUN / "profile")])
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
    (OUT / "probe.jsonl").write_text(LOG.read_text())
