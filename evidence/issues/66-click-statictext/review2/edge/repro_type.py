"""Reviewer round 2 (#66): `abx type` on a StaticText ref and on a non-field element ref; text covered by its parent's
::after pseudo-element. Local page only (rv66-type.html), throwaway Chrome on 9335.
usage: python repro_type.py <repo-root> <out-dir>   (the repo root's abx code is the one exercised)"""
import os, re, subprocess, sys, time, socket, shutil
from pathlib import Path
root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
run = Path(os.environ["SCRATCH"]) / time.strftime("rv66-%H%M%S")
prof, home = run / "profile", run / "home"
prof.mkdir(parents=True); home.mkdir(parents=True)
www = root / "stealth-check/www"
shutil.copy(Path(__file__).with_name("rv66-type.html"), www / "rv66-type.html")
for p in (9335, 8771):
    with socket.socket() as s:
        assert s.connect_ex(("127.0.0.1", p)) != 0, f"port {p} busy"
log = run / "probe.jsonl"; log.touch()
srv = subprocess.Popen([sys.executable, str(root / "stealth-check/server.py"), str(www), str(log), "8771"])
env = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(prof), ABX_HOME=str(home), ABX_PACE="0", ABX_AGENT="rv66")
tx = (out / "transcript.txt").open("w")
def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(root / "abx"), "abx", *a], env=env, capture_output=True,
                       text=True, timeout=120, cwd=root)
    tx.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n"); tx.flush()
    return p
CASES = [("type", r'StaticText "Plain paragraph text"'), ("type", r'button "Plain button"'),
         ("click", r'StaticText "Pseudo covered text"')]
if os.environ.get("RV66_CASES") == "pseudo-button":  # element ref covered by its own ::after (pre-existing check)
    CASES = [("click", r'button "Pseudo covered button"')]
try:
    time.sleep(0.5)
    abx("open", "http://127.0.0.1:8771/rv66-type.html")
    for cmd, pat in CASES:
        snap = abx("snapshot").stdout
        m = re.search(r"- " + pat + r" \[(e\d+)\]", snap)
        before = re.search(r"log:(.*)", abx("text").stdout).group(1)
        r = (abx("type", m.group(1), "hi") if cmd == "type" else abx("click", m.group(1))) if m else None
        time.sleep(0.6)
        after = re.search(r"log:(.*)", abx("text").stdout).group(1)
        print(f"{cmd} {pat}: ref={m.group(1) if m else None} exit={r.returncode if r else '-'} "
              f"out={(r.stdout + r.stderr).strip().splitlines()[0] if r else 'NO REF'} | page saw:{after[len(before):] or ' nothing'}",
              flush=True)
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={prof}"])
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={prof}"])
    (www / "rv66-type.html").unlink()
