"""Verifier r1 edge cases for #66: StaticText refs on a local page (v66-edge.html), throwaway Chrome on 9335.
usage: python repro_edge.py <repo-root> <out-dir>   (the repo root's abx code is the one exercised)"""
import os, re, subprocess, sys, time, socket, shutil
from pathlib import Path
root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
run = Path(os.environ["SCRATCH"]) / time.strftime("v66edge-%H%M%S")
prof, home = run / "profile", run / "home"
prof.mkdir(parents=True); home.mkdir(parents=True)
www = root / "stealth-check/www"
shutil.copy(Path(__file__).with_name("v66-edge.html"), www / "v66-edge.html")
for p in (9335, 8771):
    with socket.socket() as s:
        assert s.connect_ex(("127.0.0.1", p)) != 0, f"port {p} busy"
log = run / "probe.jsonl"; log.touch()
srv = subprocess.Popen([sys.executable, str(root / "stealth-check/server.py"), str(www), str(log), "8771"])
env = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(prof), ABX_HOME=str(home), ABX_PACE="0", ABX_AGENT="v66")
tx = (out / "transcript.txt").open("w")
def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(root / "abx"), "abx", *a], env=env, capture_output=True,
                       text=True, timeout=120, cwd=root)
    tx.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n"); tx.flush()
    return p
CASES = ["Wrapped text that spans several lines in a narrow box", "Sibling covered text", "Plain link text",
         "Span acting as link", "Shadow root text", "Pointer none text", "Pseudo covered text", "Clipped tail text",
         "Second label text"]
try:
    time.sleep(0.5)
    abx("open", "http://127.0.0.1:8771/v66-edge.html")
    for name in CASES:
        snap = abx("snapshot").stdout
        m = re.search(r'- StaticText "' + re.escape(name) + r'" \[(e\d+)\]', snap)
        before = re.search(r"log:(.*)", abx("text").stdout).group(1)
        r = abx("click", m.group(1)) if m else None
        time.sleep(0.6)
        after = re.search(r"log:(.*)", abx("text").stdout).group(1)
        res = f"{name!r}: ref={m.group(1) if m else None} exit={r.returncode if r else '-'} " \
              f"out={(r.stdout + r.stderr).strip() if r else 'NO REF'} | page saw:{after[len(before):] or ' nothing'}"
        print(res, flush=True)
        if "#went" in after:
            abx("back")
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={prof}"])
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={prof}"])
    (www / "v66-edge.html").unlink()
