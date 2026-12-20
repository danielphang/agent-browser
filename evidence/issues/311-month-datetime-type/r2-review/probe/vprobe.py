"""#311 r2 code reviewer: r2-verifier/probe/vprobe.py with the reviewer's own CASES. Earlier doc: #311 r2 verifier: rf1-coder/probe/vprobe.py with ports from V311_CDP/V311_WEB (defaults 9345/8789) and R2 cases
on fields with no value (E*) appended. Earlier doc: #311 rf1 coder, copied from r1-verifier/probe/vprobe.py with the EXTRA cases folded into CASES, Vempty
expecting exit 1 (finding V311-2) and four more rows (V311-1 neighbours and a real date). Original doc: #311 r1 verifier probe: `abx type <field ref> <text> [flags]` on local month, datetime-local, week, time and date
fields, then the field's value from `snapshot --all`. Runs one abx tree (main or branch) over every case, N fresh
loads each, and prints the raw transcript and a RESULTS table.
usage: vprobe.py <abx project dir> <runs per case> <label>
Throwaway Chrome on CDP 9345 (fresh profile in a temp dir), stealth-check/server.py on 8789 serving probe/www plus
stealth-check/www/dates.html. No real site."""
import json, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ABX, N, LABEL = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RUN = Path(tempfile.mkdtemp(prefix=f"v311-{LABEL}-"))
WWW = RUN / "www"
shutil.copytree(HERE / "www", WWW)
shutil.copy(ROOT / "stealth-check/www/dates.html", WWW / "dates.html")
LOG = HERE / f"keylog-{LABEL}.jsonl"
LOG.write_text("")
ENV = dict(os.environ, ABX_PORT=os.environ.get("V311_CDP", "9345"), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="v311")
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), os.environ.get("V311_WEB", "8789")])
B = "http://127.0.0.1:" + os.environ.get("V311_WEB", "8789")
# page, field, text, flags, the value the text names (None: the text names no value the field can hold; "" : the
# text leaves the field with no value)
CASES = [  # r2 code reviewer: 24-hour times into 12-hour parts, a named month written out, letters before a number
    ("/v311.html", "Vtime", "13:15", ["--clear"], "13:15"),
    ("/v311.html", "Vtime", "00:30", ["--clear"], "00:30"),
    ("/v311.html", "Vtime", "12:00 AM", ["--clear"], "00:00"),
    ("/v311.html", "Vtime", "9:05", ["--clear"], "09:05"),
    ("/v311.html", "Vwhen", "02/16/2029 13:15", ["--clear"], "2029-02-16T13:15"),
    ("/v311.html", "Vwhen", "02/16/2029 09:05", ["--clear"], "2029-02-16T09:05"),
    ("/v311.html", "Vmonth", "March 2028", ["--clear"], "2028-03"),
    ("/v311.html", "Vdate", "Feb 16, 2029", ["--clear"], "2029-02-16"),
    ("/v311.html", "Edate", "2/16/2029", [], "2029-02-16"),
]
if os.environ.get("V311_CASES"):
    CASES = [c for c in CASES if re.search(os.environ["V311_CASES"], f"{c[1]} {c[2]}")]


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def field(out, name):
    return next((l.strip() for l in out.splitlines()
                 if re.match(rf'- (?!spinbutton)\w+ "{re.escape(name)}"', l.strip())), "")


results = []
try:
    time.sleep(0.5)
    print("abx:", ABX, "label:", LABEL)
    for page, name, text, flags, want in CASES:
        for _ in range(N):
            abx("open", B + page)
            s = abx("snapshot", "--all")
            m = re.search(r"\[(\w+)\]\s*$", field(s.stdout, name))
            t = abx("type", m[1] if m else "e0", text, *flags)
            a = abx("snapshot", "--all")
            v = re.search(r'= "(.*?)"', field(a.stdout, name))
            got = v[1] if v else ("" if field(a.stdout, name) else "<field not found>")
            line1 = ((t.stdout + t.stderr).strip().splitlines() or [""])[0]
            right = (t.returncode == 0 and line1 == "ok" and got == want) if want is not None else \
                (t.returncode == 1 and line1.startswith("error:"))
            results.append(dict(field=name, text=text, flags=flags, exit=t.returncode, line1=line1, value=got,
                                want=want, right=right))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
print("RESULTS")
for r in results:
    print(json.dumps(r))
