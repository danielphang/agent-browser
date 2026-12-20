"""#311 r1 coder: run abx command scripts against www/edge.html (Season = month, Local when = datetime-local) on a
throwaway Chrome (CDP 9341, fresh profile) and stealth-check/server.py on 8775. No real site.
usage: probe.py <abx project dir> <steps.json>
steps.json: a list of runs; each run is a list of argv lists. "{Season}"/"{Local when}"/"{Season.Year}" etc. in an
argv are replaced by the ref of that field (or that part of it) in the latest `snapshot --all`."""
import json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

ABX, STEPS = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
HERE = Path(__file__).resolve().parent
SERVER = HERE.parents[4] / "stealth-check/server.py"
RUN = Path(tempfile.mkdtemp(prefix="abx311-"))
ENV = dict(os.environ, ABX_PORT="9341", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="c311")
srv = subprocess.Popen([sys.executable, str(SERVER), str(HERE / "www"), str(RUN / "log.jsonl"), "8775"])
B = "http://127.0.0.1:8775"


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def refs(out):
    """{"Season": e4, "Season.Year": e89, ...} from a snapshot --all."""
    found, field = {}, None
    for line in out.splitlines():
        if m := re.match(r'- (?!spinbutton|StaticText|button)\w+ "(.*?)".*\[(\w+)\]\s*$', line.strip()):
            field = m[1]
            found[field] = m[2]
        elif (m := re.match(r'- spinbutton "(\S+)\b.*\[(\w+)\]\s*$', line.strip())) and field:
            found[f"{field}.{m[1]}"] = m[2]
    return found


def value(out, name):
    m = re.search(rf'^\s*- \w+ "{re.escape(name)}" = "(.*?)"', out, re.M)
    return m and m[1]


try:
    time.sleep(0.5)
    print("abx:", ABX)
    results = []
    for steps in STEPS:
        abx("open", B + "/edge.html")
        known = refs(abx("snapshot", "--all").stdout)
        line = []
        for argv in steps:
            argv = [re.sub(r"\{(.+?)\}", lambda m: known.get(m[1], "e0"), a) for a in argv]
            if argv[0] == "@js":
                p = subprocess.run(["uv", "run", "--project", str(ABX), "python", str(HERE / "probe_js.py"), *argv[1:]],
                                   env=ENV, capture_output=True, text=True)
                print(f"$ probe_js {' '.join(argv[1:])}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
            else:
                p = abx(*argv)
            line.append((argv, p.returncode, (p.stdout + p.stderr).strip().splitlines()[:1]))
            if argv[0] == "snapshot":
                known = refs(p.stdout) or known
        a = abx("snapshot", "--all").stdout
        results.append((line, value(a, "Season"), value(a, "Local when")))
    print("RESULTS")
    for r in results:
        print(json.dumps(r))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
