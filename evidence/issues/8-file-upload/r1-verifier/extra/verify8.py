#!/usr/bin/env python3
"""r1-verifier #8: adversarial abx upload runs on a throwaway Chrome (port 9341, web 8791), local pages only.
usage: uv run --project abx python verify8.py <worktree> <outdir>"""
import json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path
ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
SCR = Path("/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v8-" + time.strftime("%H%M%S"))
WWW, HOME, FILES, LOG = SCR / "www", SCR / "home", SCR / "files", OUT / "probe.jsonl"
PORT, WEB = 9341, 8791
assert PORT not in {9222, 9333, 9334, 9335, 9336, 9337, 9338, 9339}
shutil.copytree(ROOT / "stealth-check/www", WWW); shutil.copy(Path(__file__).parent / "upload2.html", WWW)
HOME.mkdir(parents=True); FILES.mkdir(); OUT.mkdir(parents=True, exist_ok=True); LOG.write_text("")
TR = (OUT / "transcript.txt").open("w")
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
ENV.update(ABX_HOME=str(HOME), ABX_PROFILE=str(SCR / "profile"), ABX_PORT=str(PORT), ABX_PACE="0", ABX_AGENT="v8")
BASE = f"http://127.0.0.1:{WEB}"

def abx(*a):
    t = time.time(); p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], capture_output=True, text=True, env=ENV, timeout=120)
    TR.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time()-t:.2f}s]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n"); TR.flush()
    return p

def ref(s, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}" \[(e\d+)\]', s, re.M); return m.group(1) if m else None

def up(tag, wait=4):
    time.sleep(wait)
    ls = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    ls = [l for l in ls if l.get("tag") == tag]
    if not ls: return None
    pid = max(ls, key=lambda l: l["wall"])["pid"]
    return max((l for l in ls if l["pid"] == pid), key=lambda l: l["wall"])

def report(name, data):
    line = f"CASE {name} :: {json.dumps(data, default=str)}"
    print(line, flush=True); TR.write(line + "\n\n")

srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
try:
    for _ in range(50):
        try: urllib.request.urlopen(BASE + "/upload.html", timeout=0.5); break
        except OSError: time.sleep(0.1)
    a, b = FILES / "a.txt", FILES / "b.txt"; a.write_text("AAA\n"); b.write_text("BBBB\n")
    d = FILES / "folder"; d.mkdir(); (d / "x.txt").write_text("x")

    # V1: refused (two files into single) then retry one file on the SAME page load: does a chooser open again?
    abx("open", f"{BASE}/upload.html?tag=v1"); s = abx("snapshot").stdout; r = ref(s, "button", "Resume")
    p1 = abx("upload", r, str(a), str(b)); p2 = abx("upload", r, str(a)); pl = up("v1")
    report("V1 refuse-then-retry same input", dict(first=[p1.returncode, p1.stdout.strip()], retry=[p2.returncode, p2.stdout.strip()], up=pl and pl.get("up")))

    # V2: upload twice into the same input (person changes their mind)
    abx("open", f"{BASE}/upload.html?tag=v2"); s = abx("snapshot").stdout; r = ref(s, "button", "Resume")
    p1 = abx("upload", r, str(a)); p2 = abx("upload", r, str(b)); pl = up("v2")
    report("V2 upload twice same input", dict(first=[p1.returncode, p1.stdout.strip()], second=[p2.returncode, p2.stdout.strip()],
           up=pl and [(e["ty"], e["tr"], [f["name"] for f in e["files"]]) for e in pl.get("up") or []],
           probe=pl and {k: pl[k] for k in ("webdriver", "cdpNow", "cdpEver", "untrustedInput", "globals")}))

    # V3: no-chooser refusal then upload on same page load (interception left off / no stale event)
    abx("open", f"{BASE}/upload.html?tag=v3"); s = abx("snapshot").stdout
    p1 = abx("upload", ref(s, "button", "Does nothing"), str(a)); p2 = abx("upload", ref(s, "button", "Resume"), str(a)); pl = up("v3")
    report("V3 no-chooser then real upload", dict(first=[p1.returncode, p1.stdout.strip()], second=[p2.returncode, p2.stdout.strip()], up=pl and pl.get("up")))

    # V4..V7 on upload2.html
    abx("open", f"{BASE}/upload2.html?tag=v4"); s = abx("snapshot"); report("V4 snapshot of upload2", s.stdout)
    s = s.stdout
    for name, role, label, files in [("V5 label-for opener (hidden input)", "button", "Upload CV", [a]),
                                     ("V6 async opener (input.click() 800ms after click)", "button", "Attach later", [a]),
                                     ("V7 webkitdirectory input given a folder", "button", "Folder", [d]),
                                     ("V7b webkitdirectory input given a file", "button", "Folder", [a]),
                                     ("V8 accept=.pdf input given a .txt", "button", "PDF only", [a])]:
        r = ref(s, role, label) or ref(s, "label", label) or ref(s, "generic", label)
        p = abx("upload", r or "e0", *map(str, files))
        report(name, dict(ref=r, exit=p.returncode, out=p.stdout.strip(), err=p.stderr.strip()[-200:]))
    pl = up("v4")
    report("V4-8 page events", dict(up=pl and pl.get("up"), probe=pl and {k: pl[k] for k in ("webdriver", "cdpNow", "cdpEver", "untrustedInput", "globals")}))
    k = abx("click", ref(s, "button", "Attach later") or "e0"); report("V9 later click works", [k.returncode, k.stdout.strip()])
finally:
    for sig in ("-TERM", "-9"):
        subprocess.run(["pkill", sig, "-f", f"user-data-dir={SCR}"], capture_output=True); time.sleep(1)
    srv.terminate()
