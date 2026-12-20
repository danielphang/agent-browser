"""#283 r1 verifier: `abx type <field ref> <text> --clear` on date/time inputs styled or placed the way sites do it,
main vs branch, same pages, same texts. usage: edge.py <abx project dir> <www dir> <runs>
Throwaway Chrome on 9346 (fresh profile), local server stealth-check/server.py on 8791. No real site."""
import os, re, subprocess, sys, tempfile, time
from pathlib import Path

ABX, WWW, N = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
SERVER = Path(__file__).resolve().parents[5] / "stealth-check/server.py"
RUN = Path(tempfile.mkdtemp(prefix="abx283v-"))
ENV = dict(os.environ, ABX_PORT="9346", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="v283")
srv = subprocess.Popen([sys.executable, str(SERVER), str(WWW), str(RUN / "log.jsonl"), "8791"])
B = "http://127.0.0.1:8791"
# page, field name, which match (0 = first), text, flags
CASES = [
    ("/edge.html", "Stretch date", 0, "02/16/2029", ["--clear"]),
    ("/edge.html", "Nomonth date", 0, "16/2029", ["--clear"]),
    ("/edge.html", "Season", 0, "03/2028", ["--clear"]),
    ("/edge.html", "Local when", 0, "02/16/2029 10:30 AM", ["--clear"]),
    ("/edge.html", "Week no", 0, "05/2028", ["--clear"]),
    ("/edge.html", "Rtl date", 0, "02/16/2029", ["--clear"]),
    ("/edge.html", "Narrow date", 0, "02/16/2029", ["--clear"]),
    ("/frames283.html", "Tee date", 0, "02/16/2029", ["--clear"]),
    ("/frames283.html", "Tee date", 1, "02/16/2029", ["--clear"]),
    ("/dates.html", "Tee time", 0, "10:30 PM", []),
    ("/edgeprobe.html?tag=v283", "Probe date", 0, "02/16/2029", ["--clear"]),
    ("/edgeprobe.html?tag=v283", "Probe time", 0, "10:30 PM", ["--clear"]),
]
OUT = Path(os.environ.get("V283_OUT", "."))
if os.environ.get("V283_CASES"):  # JSON list of [page, name, i, text, flags]
    import json
    CASES = [tuple(c) for c in json.loads(os.environ["V283_CASES"])]


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def field(out, name, i):
    lines = [l.strip() for l in out.splitlines()
             if re.match(rf'- (?!spinbutton)\w+ "{re.escape(name)}"', l.strip())]
    return lines[i] if len(lines) > i else None


try:
    time.sleep(0.5)
    print("abx:", ABX)
    results = []
    for page, name, i, text, flags in CASES:
        for _ in range(N):
            abx("open", B + page)
            s = abx("snapshot", "--all")
            m = re.search(r"\[(\w+)\]\s*$", field(s.stdout, name, i) or "")
            t = abx("type", m[1] if m else "e0", text, *flags)
            a = abx("snapshot", "--all")
            v = re.search(r'= "(.*?)"', field(a.stdout, name, i) or "")
            results.append((name, i, text, t.returncode, t.stdout.strip().splitlines()[:1] + t.stderr.strip().splitlines()[-1:],
                            v and v[1]))
    print("RESULTS")
    for r in results:
        print(r)
finally:
    if (RUN / "log.jsonl").exists():
        (OUT / "probe-log.jsonl").write_bytes((RUN / "log.jsonl").read_bytes())
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
