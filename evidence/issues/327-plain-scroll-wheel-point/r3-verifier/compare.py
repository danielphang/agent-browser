"""#327 r3 verifier (r2-verifier/compare.py): one line per case from repro-*.txt (repro.sh output): per run, the scroll's exit, wall time and the
page state line. Usage: python3 compare.py repro-main.txt repro-branch.txt [repro-r1head.txt]."""
import re
import sys


def parse(path):
    cases, case, last = {}, None, None
    for ln in open(path):
        ln = ln.rstrip("\n")
        if m := re.match(r"== (\S+?)-? run (\d+)$", ln):
            case = m.group(1)
            last = None
        elif ln.startswith("$ abx scroll"):
            last = "scroll"
        elif last == "scroll" and (m := re.match(r"exit=(\d+) time=([\d.]+) s", ln)):
            cases.setdefault(case, []).append([f"exit {m.group(1)} {float(m.group(2)):.2f}s", ""])
            last = "state"
        elif last == "state" and re.match(r"^\w+=\d", ln):
            cases[case][-1][1] = ln
            last = None
    return cases


runs = {p: parse(p) for p in sys.argv[1:]}
order = list(dict.fromkeys(c for r in runs.values() for c in r))
for c in order:
    print(f"== {c}")
    for p, r in runs.items():
        print(f"   {p:<18}: " + " | ".join(f"{e} {s}" for e, s in r.get(c, [])))
