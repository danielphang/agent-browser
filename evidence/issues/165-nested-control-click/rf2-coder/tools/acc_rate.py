"""#165 rf2 coder. usage: acc_rate.py <abx project> <www dir with card-rect.html> <out file> <n>
Prints the rects of card.html's #acc checkbox and its #terms link, then clicks the checkbox ref n times (one page, a
fresh snapshot each time) and tallies what abx printed and the mousedowns. Throwaway Chrome on 9347, server 8797."""
import collections, json, os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ABX, WWW, OUT, N = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
RUN = Path(tempfile.mkdtemp(prefix="acc165-"))
LOG = RUN / "probe.jsonl"
LOG.touch()
ENV = dict(os.environ, ABX_PORT="9347", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="acc165")
NAME = "I accept the terms of service and privacy policy"


def abx(*a):
    return subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True,
                          timeout=120)


def downs():
    best = {}
    for ln in LOG.read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if l.get("page", "").endswith("card-rect.html") and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
            best[l["pid"]] = l
    return [(c["el"], c["x"], c["y"]) for l in sorted(best.values(), key=lambda l: l["wall"]) for c in l["x"]["clicks"]]


srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(LOG), "8797"])
out = OUT.open("w")
try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8797/card-rect.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    abx("open", "http://127.0.0.1:8797/card-rect.html?tag=acc")
    time.sleep(0.5)
    out.write(next(l for l in abx("text").stdout.splitlines() if "RECT" in l) + "\n")
    tally = collections.Counter()
    for i in range(N):
        m = re.search(r'- checkbox "%s"[^\[]*\[(e\d+)\]' % re.escape(NAME), abx("snapshot").stdout)
        n = len(downs())
        p = abx("click", m[1] if m else "e0")
        time.sleep(0.4)
        line1 = ((p.stdout + p.stderr).splitlines() or [""])[0]
        new = downs()[n:]
        tally[(p.returncode, line1, tuple(e for e, _, _ in new))] += 1
        out.write(f"  #{i}: ref={m[1] if m else None} exit={p.returncode} {line1!r} mousedowns={new}\n")
    out.write(f"RESULT checkbox \"{NAME}\" click x{N}: (exit, line1, mousedowns) -> count\n")
    for k, v in tally.most_common():
        out.write(f"    {v}x {k}\n")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    out.close()
