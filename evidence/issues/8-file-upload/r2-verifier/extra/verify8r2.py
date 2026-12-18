#!/usr/bin/env python3
"""r2-verifier #8: adversarial abx upload runs + a non-upload regression smoke on a throwaway Chrome (port 9343,
web 8793), local pages only. usage: uv run --project abx python verify8r2.py <worktree> <outdir>"""
import json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path
ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
SCR = Path("/private/tmp/claude-501/-Users-dphang-dev-agent-browser/cafcf137-83bc-4df2-8951-21474336a918/scratchpad/v8r2-" + time.strftime("%H%M%S"))
WWW, HOME, FILES, LOG = SCR / "www", SCR / "home", SCR / "files", OUT / "probe.jsonl"
PORT, WEB = 9343, 8793
assert PORT not in {9222, 9333, 9334, 9335, 9336, 9337, 9338, 9339, 9341}
shutil.copytree(ROOT / "stealth-check/www", WWW); shutil.copy(Path(__file__).parent / "upload3.html", WWW)
HOME.mkdir(parents=True); FILES.mkdir(); OUT.mkdir(parents=True, exist_ok=True); LOG.write_text("")
TR = (OUT / "transcript.txt").open("w")
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
ENV.update(ABX_HOME=str(HOME), ABX_PROFILE=str(SCR / "profile"), ABX_PORT=str(PORT), ABX_PACE="0", ABX_AGENT="v8r2")
BASE = f"http://127.0.0.1:{WEB}"

def abx(*a, cwd=None):
    t = time.time(); p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], capture_output=True, text=True, env=ENV, timeout=120, cwd=cwd)
    TR.write(f"$ (cwd={cwd or os.getcwd()}) abx {' '.join(a)}\n[exit {p.returncode}] [{time.time()-t:.2f}s]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n"); TR.flush()
    return p

def ref(s, role, name):
    m = re.search(rf'^\s*- {role} "{re.escape(name)}" \[(e\d+)\]', s, re.M); return m.group(1) if m else None

def up(tag, wait=3):
    time.sleep(wait)
    ls = [json.loads(l) for l in LOG.read_text().splitlines() if l.strip()]
    ls = [l for l in ls if l.get("tag") == tag]
    if not ls: return None
    pid = max(ls, key=lambda l: l["wall"])["pid"]
    return max((l for l in ls if l["pid"] == pid), key=lambda l: l["wall"])

def res(p): return [p.returncode, p.stdout.strip(), p.stderr.strip()[-300:]]
def report(name, data):
    line = f"CASE {name} :: {json.dumps(data, default=str)}"
    print(line, flush=True); TR.write(line + "\n\n")
PROBE_KEYS = ("webdriver", "cdpNow", "cdpEver", "untrustedInput", "globals")

srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
try:
    for _ in range(50):
        try: urllib.request.urlopen(BASE + "/upload3.html", timeout=0.5); break
        except OSError: time.sleep(0.1)
    a = FILES / "a.txt"; a.write_text("AAA\n")

    abx("open", f"{BASE}/upload3.html?tag=r"); s = abx("snapshot").stdout; report("R0 snapshot of upload3", s)
    # R1 transparent input laid over a styled button (very common widget): via the visible button text, via the input
    p1 = abx("upload", ref(s, "button", "Upload photo") or "e0", str(a))
    p2 = abx("upload", ref(s, "button", "Photo overlay") or "e0", str(a))
    report("R1 overlay: button ref / input ref", dict(button=res(p1), input=res(p2)))
    # R2 the input is replaced 300 ms after the click (before abx sets files)
    p = abx("upload", ref(s, "button", "Vanishing") or "e0", str(a)); report("R2 input replaced during the pause", res(p))
    # R3 opener uses input.showPicker()
    p = abx("upload", ref(s, "button", "Show picker") or "e0", str(a)); report("R3 showPicker opener", res(p))
    # R4 disabled input
    p = abx("upload", ref(s, "button", "Disabled") or "e0", str(a)); report("R4 disabled input", res(p))
    # R7 folder refusal, then a plain upload on the same page load (orphaned intercepted chooser must not block)
    s = abx("snapshot").stdout
    p1 = abx("upload", ref(s, "button", "Folder") or "e0", str(a))
    p2 = abx("upload", ref(s, "button", "Plain") or "e0", "a.txt", cwd=str(FILES))  # R6 relative path from another cwd
    report("R7 folder refusal then plain upload (R6: relative path, cwd=files dir)", dict(folder=res(p1), plain=res(p2)))
    pl = up("r")
    report("R1-R7 page events", dict(up=pl and pl.get("up"), probe=pl and {k: pl[k] for k in PROBE_KEYS}))
    # R5 change handler submits the form (navigation right after the files land)
    s = abx("snapshot").stdout
    p = abx("upload", ref(s, "button", "Autosubmit") or "e0", str(a)); report("R5 auto-submit form on change", res(p))
    time.sleep(2); report("R5 after: location", res(abx("text", "--max", "200")))

    # regression smoke: ordinary commands still work with CDP.send now buffering events
    abx("open", f"{BASE}/index.html?tag=reg"); s = abx("snapshot")
    report("REG snapshot", res(s))
    tb = ref(s.stdout, "textbox", "") or (re.search(r'- textbox[^\[]*\[(e\d+)\]', s.stdout) or [None, None])[1]
    lk = re.search(r'- link[^\[]*\[(e\d+)\]', s.stdout)
    report("REG type", res(abx("type", tb or "e0", "hello")))
    report("REG press", res(abx("press", "Tab")))
    report("REG scroll", res(abx("scroll", "down", "300")))
    report("REG click link", res(abx("click", lk.group(1) if lk else "e0")))
    report("REG back", res(abx("back")))
    report("REG screenshot", res(abx("screenshot", str(OUT / "reg.png"))))
    report("REG wait", res(abx("wait", "--text", "a", "--timeout", "3")))
    pl = up("reg", 1); report("REG probe", pl and {k: pl[k] for k in PROBE_KEYS})
finally:
    for sig in ("-TERM", "-9"):
        subprocess.run(["pkill", sig, "-f", f"user-data-dir={SCR}"], capture_output=True); time.sleep(1)
    srv.terminate()
