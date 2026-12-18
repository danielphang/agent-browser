"""Compare two t_abx.py outputs by (status, check name): run as `python3 compare.py main.txt branch.txt`."""
import re, sys
from collections import Counter
def load(p):
    rows = Counter()
    for line in open(p):
        m = re.match(r"^(PASS|FAIL|NOT-EXERCISED) (.+?) — ", line)
        if m: rows[(m[1], m[2])] += 1
    return rows
m, b = load(sys.argv[1]), load(sys.argv[2])
names = lambda c: {n for (_, n) in c}
print("only on main:", sorted((m - b).items()))
print("only on branch:", sorted((b - m).items()))
print("PASS on main, not PASS on branch:", sorted(n for (s, n) in m if s == "PASS" and ("PASS", n) not in b))
print("FAIL on branch:", sorted(n for (s, n) in b if s == "FAIL"))
print("counts main:", Counter(s for (s, _), k in m.items() for _ in range(k)), "branch:", Counter(s for (s, _), k in b.items() for _ in range(k)))
