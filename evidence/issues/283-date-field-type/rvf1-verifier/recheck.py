"""#283 rvf1 verifier: follow skills/browser/SKILL.md's Date fields text for a field under its own stretched calendar
button, literally, on an independent page (www/trip.html) and on the coder's stretch.html, 3 fresh loads each.
Steps per run: snapshot --all; type <date ref> --clear (expect the covered-by error the text names); click <button ref>
(expect `(hidden)`); click the text field before; press Tab; ArrowUp/ArrowDown per part with Tab between; snapshot --all.
usage: recheck.py <abx project dir> <www dir> <runs>. Throwaway Chrome :9348 (fresh profile), server.py :8793."""
import json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

ABX, WWW, N = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
SERVER = Path(__file__).resolve().parents[4] / "stealth-check/server.py"
RUN = Path(tempfile.mkdtemp(prefix="abx283v-"))
ENV = dict(os.environ, ABX_PORT="9348", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="v283")
srv = subprocess.Popen([sys.executable, str(SERVER), str(WWW), str(RUN / "log.jsonl"), "8793"])


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def ref(snap, pat):
    return re.search(pat + r'[^\n]*\[(e\d+)\]', snap)[1]


def value(snap, name):
    m = re.search(rf'Date "{name}"[^\n]*= "(.*?)"', snap)
    return m and m[1]


# (page, before-field name, date name, keys after the first Tab, expected value)
CASES = [
    ("trip.html", "From city", "Depart", ["ArrowUp"] * 2 + ["Tab"] + ["ArrowUp"] * 2 + ["Tab", "ArrowUp"], "2029-05-12"),
    ("stretch.html", "Guest name", "Stretch date", ["ArrowDown", "Tab"] + ["ArrowUp"] * 5 + ["Tab"] + ["ArrowUp"] * 3,
     "2030-12-07"),
]
results = []
try:
    time.sleep(0.5)
    for page, before, name, keys, want in CASES:
        for run in range(N):
            print(f"\n### {page} run {run + 1}: SKILL recipe on '{name}', want {want}", flush=True)
            abx("open", f"http://127.0.0.1:8793/{page}")
            s = abx("snapshot", "--all").stdout
            field, before_ref = ref(s, rf'Date "{name}"'), ref(s, rf'textbox "{before}"')
            before_val = re.search(rf'textbox "{before}"[^\n]*= "(.*?)"', s)
            # the date's own button is the first `Show date picker` line after the Date line
            button = ref(s[s.index(f'Date "{name}"'):], r'button "Show date picker')
            t = abx("type", field, "02/16/2029", "--clear")
            c = abx("click", button)
            abx("click", before_ref)
            for k in ["Tab"] + keys:
                abx("press", k)
            s2 = abx("snapshot", "--all").stdout
            after_before = re.search(rf'textbox "{before}"[^\n]*= "(.*?)"', s2)
            got = value(s2, name)
            row = {"page": page, "run": run + 1, "type_err": (t.stdout + t.stderr).strip().splitlines()[0],
                   "button_err": (c.stdout + c.stderr).strip().splitlines()[0], "want": want, "got": got,
                   "before_field_unchanged": (before_val and before_val[1]) == (after_before and after_before[1])}
            print("ROW", json.dumps(row), flush=True)
            results.append(row)
    print("\nRESULTS")
    for r in results:
        print(json.dumps(r))
    ok = sum(r["got"] == r["want"] and r["before_field_unchanged"] for r in results)
    print(f"SET-AS-WANTED {ok}/{len(results)}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
