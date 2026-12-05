"""Verifier r2 (#14): navigation paths the gating checks do not cover.
Throwaway Chrome on CDP port 9337 (scratch profile), stealth-check/server.py on 8783 serving www-extra/ with a header log.
Paths: open (launch), form GET submit via press Enter, back, click a link that 301-redirects, open a URL that
301-redirects, open the current URL again, rel=noreferrer link, cross-site link (127.0.0.1 -> localhost).
Run from worktree root: uv run --project abx python <this> <outdir>"""
import json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
WWW = Path(__file__).parent / "www-extra"
SCR = Path(os.environ["SCRATCH"]) / time.strftime("navpaths-%H%M%S"); (SCR / "profile").mkdir(parents=True); (SCR / "home").mkdir()
HDR = OUT / "headers.jsonl"; HDR.write_text("")
PORT, WEB = 9337, 8783
assert PORT not in (9222, 9333, 9334, 9335)
B = f"http://127.0.0.1:{WEB}"
srv = subprocess.Popen([sys.executable, "stealth-check/server.py", str(WWW), str(SCR / "probe.jsonl"), str(WEB), str(HDR)])
env = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0", ABX_AGENT="np")
log = open(OUT / "transcript.txt", "w")
def abx(*a):
    r = subprocess.run(["uv", "run", "--project", "abx", "abx", *a], env=env, capture_output=True, text=True, timeout=120)
    log.write(f"$ abx {' '.join(a)}\n[exit {r.returncode}]\n{r.stdout}{r.stderr}\n"); log.flush(); return r
def ref(out, name, role="link"):
    m = re.search(r'- ' + role + r' "' + re.escape(name) + r'" \[(e\d+)\]', out); return m.group(1) if m else "e0"
def reqs():
    return [json.loads(l) for l in HDR.read_text().splitlines()]
def prof(h):
    d = {k.lower(): v for k, v in h or []}
    return {k: d.get(k) for k in ("sec-fetch-site", "sec-fetch-mode", "sec-fetch-dest", "sec-fetch-user", "upgrade-insecure-requests", "referer")}
steps = []
def step(label, *cmd):
    n = len(reqs()); r = abx(*cmd); time.sleep(0.8)
    new = [x for x in reqs()[n:] if not x["path"].endswith(".ico")]
    steps.append({"step": label, "cmd": "abx " + " ".join(cmd), "exit": r.returncode,
                  "doc_requests": [{"path": x["path"], "profile": prof(x["headers"]), "names": [k.lower() for k, _ in x["headers"]]} for x in new]})
    return r
try:
    for _ in range(50):
        try: urllib.request.urlopen(B + "/formdone.html?tag=ping"); break
        except Exception: time.sleep(0.1)
    HDR.write_text("")
    step("open (launch)", "open", B + "/form.html?tag=launch")
    s = abx("snapshot").stdout
    abx("type", ref(s, "Query", "textbox"), "hello")
    step("form GET submit (press Enter)", "press", "Enter")
    step("back", "back")
    step("open form page (redirect leg)", "open", B + "/form.html?tag=redir")
    s = abx("snapshot").stdout
    step("click link that 301-redirects (/sub -> /sub/)", "click", ref(s, "Redirecting link"))
    step("open URL that 301-redirects", "open", B + "/sub?tag=openredir")
    step("open the current URL again", "open", B + "/sub/?tag=openredir")
    step("open form page", "open", B + "/form.html?tag=second")
    s = abx("snapshot").stdout
    step("click rel=noreferrer link", "click", ref(s, "No-referrer link"))
    step("back", "back")
    s = abx("snapshot").stdout
    step("click cross-site link (127.0.0.1 -> localhost)", "click", ref(s, "Cross-site link"))
    (OUT / "results.json").write_text(json.dumps(steps, indent=1))
    for st in steps:
        print(st["step"], "| exit", st["exit"])
        for d in st["doc_requests"]:
            print("   ", d["path"], json.dumps(d["profile"]))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR / 'profile'}"]); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={SCR / 'profile'}"])
    srv.terminate()
