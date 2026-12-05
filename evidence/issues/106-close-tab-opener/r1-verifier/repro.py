"""#106 verifier reproduction: drive real `abx` (given project dir) against local pages on a throwaway Chrome :9335.
usage: python repro.py <abx-project-dir> <www-dir> <out-dir>"""
import json, os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ABX, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
PORT, WEB = 9335, 8772
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.mkdtemp(prefix="v106-"))
LOG = RUN / "probe.jsonl"; LOG.touch()
T = (OUT / "transcript.txt").open("w")
def env(agent):
    return dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"),
                ABX_PACE="0", ABX_AGENT=agent)
def abx(agent, *a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=env(agent), capture_output=True, text=True, timeout=120)
    T.write(f"$ ABX_AGENT={agent} abx {' '.join(a)}\n[exit {p.returncode}] [{time.time()-t0:.2f}s]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n"); T.flush()
    return p.returncode, p.stdout
def pages():
    l = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())
    ps = [(t["id"], t["url"]) for t in l if t["type"] == "page"]
    T.write(f"# /json/list pages: {ps}\n"); T.flush()
    return [u for _, u in ps]
def note(s):
    T.write(f"# {s}\n"); T.flush(); print(s, flush=True)
def ref(out, role, name):
    for ln in out.splitlines():
        m = re.match(r'^\s*- (\S+) "(.*?)".*\[(e\d+)\]', ln)
        if m and m.group(1) == role and m.group(2) == name:
            return m.group(3)
    return "e0"
def logrows():
    out = []
    for ln in LOG.read_text().splitlines():
        try: out.append(json.loads(ln))
        except ValueError: pass
    return out
res = {}
srv = subprocess.Popen([sys.executable, str(ABX.parent / "stealth-check" / "server.py"), str(WWW), str(LOG), str(WEB)])
try:
    time.sleep(1)
    # S1: the issue's proof — target=_blank on the probe page, back, back
    a = "s1"
    abx(a, "open", f"{BASE}/index.html?tag=v1"); c, s = abx(a, "snapshot")
    abx(a, "click", ref(s, "link", "Open page two"))
    c1, o1 = abx(a, "back")   # no previous page in the adopted tab
    p1 = pages()
    c2, o2 = abx(a, "snapshot")
    res["S1_back_closes"] = c1 == 0 and "closed tab:" in o1 and not any("page2" in u for u in p1) and "index.html" in o2.splitlines()[1]
    note(f"S1 back exit={c1} out={o1!r} pages={p1} -> {res['S1_back_closes']}")
    # S2: chain opener -> child -> grand; back, back, back (third in agent window: must refuse, close nothing)
    a = "s2"
    abx(a, "open", f"{BASE}/v106-opener.html"); c, s = abx(a, "snapshot")
    abx(a, "click", ref(s, "link", "Open child")); c, s = abx(a, "snapshot")
    abx(a, "click", ref(s, "link", "Open grandchild"))
    b1 = abx(a, "back"); pa = pages()
    b2 = abx(a, "back"); pb = pages()
    n_before = len(pb)
    b3 = abx(a, "back"); pc = pages()
    b4 = abx(a, "back"); pd = pages()  # agent window, history used up: must refuse, close nothing
    res["S2_agent_window_refuses"] = b4[0] == 1 and "no previous page" in b4[1] and len(pd) == n_before
    note(f"S2 b4={b4} pages={pd} -> {res['S2_agent_window_refuses']}")
    res["S2_chain"] = (b1[0] == 0 and "v106-child.html" in b1[1].splitlines()[-1] and b2[0] == 0
                       and "v106-opener.html" in b2[1].splitlines()[-1]
                       and "closed tab" not in b3[1] and len(pc) == n_before)  # b3: agent window, history left -> navigates, closes nothing
    note(f"S2 b1={b1} b2={b2} b3={b3} -> {res['S2_chain']}")
    # S3: adopted tab with a beforeunload guard, user-activated by a click; back
    a = "s3"
    abx(a, "open", f"{BASE}/v106-opener.html"); c, s = abx(a, "snapshot")
    abx(a, "click", ref(s, "link", "Open leave-guard")); c, s = abx(a, "snapshot")
    abx(a, "click", ref(s, "button", "Arm")); abx(a, "type", ref(s, "textbox", "Draft"), "hello")
    before = pages()
    c3, o3 = abx(a, "back"); time.sleep(2); after = pages()
    still = any("v106-bu" in u for u in after)
    note(f"S3 back exit={c3} out={o3!r} bu-tab still open={still}")
    c4, o4 = abx(a, "snapshot")
    abx(a, "click", ref(o4, "button", "Show storage")); c5, o5 = abx(a, "text")
    ls = next((l for l in o5.splitlines() if l.strip().startswith("ls:")), "")
    note(f"S3 opener localStorage after close: {ls!r}")
    res["S3_localStorage"] = ls
    note(f"S3 next snapshot exit={c4} head={o4.splitlines()[:2]!r}")
    res["S3_beforeunload_reported_truthfully"] = not (c3 == 0 and "closed tab:" in o3 and still)
    res["S3_detail"] = {"back_exit": c3, "back_out": o3, "bu_tab_still_open": still, "pages_after": after,
                        "next_snapshot_exit": c4, "next_snapshot_head": o4.splitlines()[:2]}
    time.sleep(1)
    res["log_rows"] = logrows()
    note(f"probe log events: {[r.get('ev') for r in res['log_rows'] if 'ev' in r]}")
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", str(RUN / "profile")])
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
    (OUT / "probe.jsonl").write_text(LOG.read_text())
