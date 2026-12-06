"""#165 r1 verifier: replays repro.py's order (click the inner button x3, hover the filled card x3, then hover the Red shoe card x3), six times, to see whether a hover refusal on Red shoe follows from that order.
Each drawn point on Red shoe is on its button with p=0.5, so 10 straight is 1 in 1024. Same harness as repro.py.
usage: python hover_seq.py <abx project dir> <www dir> <out file> [n]"""
import json, os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ABX, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
N = int(sys.argv[4]) if len(sys.argv) > 4 else 20
PORT, WEB = 9343, 8793
RUN = Path(tempfile.mkdtemp(prefix="v165h-"))
LOG = RUN / "probe.jsonl"; LOG.touch()
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"),
           ABX_PACE="0", ABX_AGENT="v165h")
out = OUT.open("w")
def say(s):
    print(s, flush=True); out.write(s + "\n")
def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True, timeout=120)
    return p.returncode, ((p.stdout + p.stderr).splitlines() or [""])[0]
srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), str(WEB)])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{WEB}/card.html", timeout=0.5); break
        except OSError:
            time.sleep(0.1)
    say(f"abx project: {ABX} run dir: {RUN}")
    say(str(abx("open", f"http://127.0.0.1:{WEB}/card.html?tag=v165h")))
    snap = subprocess.run(["uv", "run", "--project", str(ABX), "abx", "snapshot"], env=ENV, capture_output=True, text=True).stdout
    card = re.search(r'- link "Red shoe" \[(e\d+)\]', snap)[1]
    cart = re.search(r"- button \"Add to cart\" \[(e\d+)\]", snap)[1]; full = re.search(r"- link \"Blue shoe\" \[(e\d+)\]", snap)[1]
    for rep in range(6):
        seq = "hover"
        for c in [cart] * 3: abx("click", c)
        for c in [full] * 3: abx("hover", c)
        rs = []
        for i in range(N):
            t = time.monotonic(); r = abx(seq, card); rs.append((r[0], r[1], round(time.monotonic() - t, 2)))
        refused = [r for r in rs if r[0]]
        say(f"RESULT {seq} {card} x{N}: refused {len(refused)} of {N}: {sorted(set(r[1] for r in refused))}")
        say(f"  per call (exit, line1, seconds): {rs}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate(); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    out.close()
