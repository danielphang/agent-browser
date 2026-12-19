"""Per-check status of gating t_abx.py checks (INFO skipped): main = r1-coder/it-red (tests commit 92289a1d, main's
code) vs each branch run given. Prints checks PASS on main but not PASS on a branch run, and the counts."""
import json, sys
from collections import Counter

def load(p):
    out = {}
    for st, name, *_ in json.load(open(p)):
        if st != "INFO":
            out.setdefault(name, []).append(st)
    return out

main = load(sys.argv[1])
for p in sys.argv[2:]:
    br = load(p)
    worse = [n for n in main if "PASS" in main[n] and main[n] != br.get(n)]
    better = [n for n in br if main.get(n) != br[n] and n not in worse]
    print(f"== main {sys.argv[1]} vs branch {p}")
    print("main:", dict(Counter(s for v in main.values() for s in v)), " branch:", dict(Counter(s for v in br.values() for s in v)))
    print("PASS on main, not PASS on branch:", len(worse))
    for n in worse:
        print("  ", main[n], "->", br.get(n), "::", n)
    print("differ otherwise (branch better or new):", len(better))
    for n in better:
        print("  ", main.get(n), "->", br[n], "::", n[:140])
