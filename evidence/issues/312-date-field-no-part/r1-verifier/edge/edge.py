"""#312 r1 verifier edge repro: `abx type <field ref> <text> --clear` on date and time fields the coder's repro did not
cover (www/edge.html, www/frame.html). usage: edge.py <abx project dir> <runs>. Throwaway Chrome on CDP 9341 (fresh
profile), stealth-check/server.py on 8781 serving www/ next to this file. No real site. Prints each command with its
exit code, then one RESULTS row per run: (field, text, type exit, type's first output line, value after, events the
page saw)."""
import os, re, subprocess, sys, tempfile, time
from pathlib import Path

ABX, N = Path(sys.argv[1]), int(sys.argv[2])
HERE = Path(__file__).resolve().parent
SERVER = HERE.parents[4] / "stealth-check/server.py"
RUN = Path(tempfile.mkdtemp(prefix="abx312v-"))
ENV = dict(os.environ, ABX_PORT="9341", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_AGENT="r312v")
srv = subprocess.Popen([sys.executable, str(SERVER), str(HERE / "www"), str(RUN / "log.jsonl"), "8781"])
EDGE, FRAME = "http://127.0.0.1:8781/edge.html", "http://127.0.0.1:8781/frame.html"
CASES = [(EDGE, "Wrap date", "02/16/2029"), (EDGE, "Noedit month", "02/2029"), (EDGE, "Noedit week", "08/2029"),
         (EDGE, "Noedit dtl", "02/16/2029 11:30 PM"), (EDGE, "Readonly date", "02/16/2029"),
         (EDGE, "Zerow date", "02/16/2029"), (EDGE, "Faint date", "02/16/2029"), (EDGE, "Ink date", "02/16/2029"),
         (EDGE, "Far date", "02/16/2029"), (FRAME, "Framed date", "02/16/2029")]


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def field(out, name):
    return next((l.strip() for l in out.splitlines() if re.match(rf'- \S+ "{re.escape(name)}"', l.strip())), "")


try:
    time.sleep(0.5)
    print("abx:", ABX, "git:", subprocess.run(["git", "-C", str(ABX), "rev-parse", "HEAD"], capture_output=True,
                                              text=True).stdout.strip() or "(not a checkout)")
    results = []
    for page, name, text in CASES:
        for _ in range(N):
            abx("open", page)
            s = abx("snapshot", "--all")
            m = re.search(r"\[((?:f\d+)?e\d+)\]\s*$", field(s.stdout, name))
            t = abx("type", m[1] if m else "e0", text, "--clear")
            a = abx("snapshot", "--all")
            v = re.search(r'= "(.*?)"', field(a.stdout, name))
            log = re.search(r"events:.*", abx("text").stdout)
            out = (t.stdout + t.stderr).strip().splitlines()
            results.append((name, text, t.returncode, out[:1], v and v[1], log and log[0]))
    print("RESULTS")
    for r in results:
        print(r)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
