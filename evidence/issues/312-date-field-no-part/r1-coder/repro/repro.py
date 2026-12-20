"""#312 r1 coder repro: `abx type <field ref> <text> --clear` on date and time fields whose page hides their parts.
usage: repro.py <abx project dir> <runs>. Throwaway Chrome on CDP 9340 (fresh profile), stealth-check/server.py on
8780 serving www/ next to this file. No real site. Prints each command with its exit code, then one RESULTS row per
run: (field, text, type exit, type's first/last output line, value after, events the page saw)."""
import os, re, subprocess, sys, tempfile, time
from pathlib import Path

ABX, N = Path(sys.argv[1]), int(sys.argv[2])
HERE = Path(__file__).resolve().parent
SERVER = HERE.parents[4] / "stealth-check/server.py"
RUN = Path(tempfile.mkdtemp(prefix="abx312-"))
ENV = dict(os.environ, ABX_PORT="9340", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_AGENT="r312")
srv = subprocess.Popen([sys.executable, str(SERVER), str(HERE / "www"), str(RUN / "log.jsonl"), "8780"])
PAGE = "http://127.0.0.1:8780/hidden-parts.html"
CASES = [("Noedit date", "02/16/2029"), ("Noedit time", "11:30 PM"), ("Noparts date", "02/16/2029"),
         ("Unseen date", "02/16/2029"), ("Clear date", "02/16/2029"),
         ("Gone date", "02/16/2029"), ("Shown date", "02/16/2029")]


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def field(out, name):
    return next((l.strip() for l in out.splitlines() if re.match(rf'- (Date|InputTime) "{re.escape(name)}"', l.strip())),
                "")


try:
    time.sleep(0.5)
    print("abx:", ABX, "git:", subprocess.run(["git", "-C", str(ABX), "rev-parse", "HEAD"], capture_output=True,
                                              text=True).stdout.strip() or "(not a checkout)")
    results = []
    for name, text in CASES:
        for _ in range(N):
            abx("open", PAGE)
            s = abx("snapshot", "--all")
            m = re.search(r"\[(e\d+)\]\s*$", field(s.stdout, name))
            t = abx("type", m[1] if m else "e0", text, "--clear")
            a = abx("snapshot", "--all")
            v = re.search(r'= "(.*?)"', field(a.stdout, name))
            log = re.search(r"events:.*", abx("text").stdout)
            out = (t.stdout + t.stderr).strip().splitlines()
            results.append((name, text, t.returncode, out[:1] + out[-1:], v and v[1], log and log[0]))
    print("RESULTS")
    for r in results:
        print(r)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
