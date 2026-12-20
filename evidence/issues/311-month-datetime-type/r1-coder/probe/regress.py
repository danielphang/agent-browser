"""#311 r1 coder: `abx type <field ref> <text> [--clear]` on local date and time fields, then the field's value from
`snapshot --all`; run once with main's abx and once with the branch's, same pages and texts.
usage: regress.py <abx project dir> <runs per case>   (throwaway Chrome on CDP 9341, fresh profile; stealth-check/
server.py on 8775 serving probe/www plus stealth-check/www/dates.html; no real site)"""
import os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ABX, N = Path(sys.argv[1]), int(sys.argv[2])
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RUN = Path(tempfile.mkdtemp(prefix="abx311r-"))
WWW = RUN / "www"
shutil.copytree(HERE / "www", WWW)
shutil.copy(ROOT / "stealth-check/www/dates.html", WWW / "dates.html")
ENV = dict(os.environ, ABX_PORT="9341", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="c311")
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(RUN / "log.jsonl"), "8775"])
B = "http://127.0.0.1:8775"
CASES = [  # page, field, text, flags, the value the text names (None: the text names no value the field can hold)
    ("/edge.html", "Season", "03/2028", ["--clear"], "2028-03"),
    ("/edge.html", "Season", "3/2028", ["--clear"], "2028-03"),
    ("/edge.html", "Season", "March 2028", ["--clear"], "2028-03"),
    ("/edge.html", "Local when", "02/16/2029 10:30 AM", ["--clear"], "2029-02-16T10:30"),
    ("/edge.html", "Local when", "02/16/2029, 10:30 AM", ["--clear"], "2029-02-16T10:30"),
    ("/edge.html", "Local when", "2/16/2029 10:30 PM", ["--clear"], "2029-02-16T22:30"),
    ("/edge.html", "Local when", "021620291030AM", ["--clear"], None),
    ("/edge.html", "Week no", "05/2028", ["--clear"], "2028-W05"),
    ("/edge.html", "Rtl date", "02/16/2029", ["--clear"], "2029-02-16"),
    ("/edge.html", "Narrow date", "02/16/2029", ["--clear"], "2029-02-16"),
    ("/edge.html", "Nomonth date", "16/2029", ["--clear"], "2029-01-16"),
    ("/edge-r2.html", "Hidmonth date", "16/2029", ["--clear"], "2029-01-16"),
    ("/edge-r2.html", "Noedit date", "02/16/2029", ["--clear"], "2029-02-16"),
    ("/edge-r2.html", "Nohour time", "10:30 PM", [], "22:30"),
    ("/dates.html", "Tee date", "02/16/2029", ["--clear"], "2029-02-16"),
    ("/dates.html", "Tee date", "1/5/2028", ["--clear"], "2028-01-05"),
    ("/dates.html", "Tee date", "16/02/2029", ["--clear"], None),
    ("/dates.html", "Tee date", "02/16/2029 10:30", ["--clear"], None),
    ("/dates.html", "Tee time", "10:30 PM", [], "22:30"),
    ("/dates.html", "Tee when", "02/16/2029 10:30 AM", ["--clear"], "2029-02-16T10:30"),
    ("/dates.html", "Tee time", "01/15/2028", ["--clear"], None),  # added after the first runs; run alone (time-date-*)
]
if os.environ.get("C311_CASES"):
    CASES = [c for c in CASES if re.search(os.environ["C311_CASES"], f"{c[1]} {c[2]}")]


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def field(out, name):
    return next((l.strip() for l in out.splitlines()
                 if re.match(rf'- (?!spinbutton)\w+ "{re.escape(name)}"', l.strip())), "")


try:
    time.sleep(0.5)
    print("abx:", ABX)
    results = []
    for page, name, text, flags, want in CASES:
        for _ in range(N):
            abx("open", B + page)
            s = abx("snapshot", "--all")
            m = re.search(r"\[(\w+)\]\s*$", field(s.stdout, name))
            t = abx("type", m[1] if m else "e0", text, *flags)
            a = abx("snapshot", "--all")
            v = re.search(r'= "(.*?)"', field(a.stdout, name))
            results.append((name, text, t.returncode, (t.stdout + t.stderr).strip().splitlines()[:1], v and v[1], want))
    print("RESULTS  (field, text, exit, first line, value after, value the text names)")
    for r in results:
        print(r)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
