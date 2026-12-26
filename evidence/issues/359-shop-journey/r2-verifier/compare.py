"""r1 verifier (copied by r2 verifier): compare two t_abx.py results.json files by check name (status counts per name, INFO rows dropped)."""
import json, sys
from collections import Counter
def load(p):
    return Counter((s, n) for s, n, *_ in json.load(open(p)) if s != "INFO")
main, branch = load(sys.argv[1]), load(sys.argv[2])
names = sorted({n for _, n in main} | {n for _, n in branch})
for label, a in (("main", main), ("branch", branch)):
    print(label, dict(Counter(s for (s, _), k in a.items() for _ in range(k))))
diff = 0
for n in names:
    m = {s: k for (s, nn), k in main.items() if nn == n}
    b = {s: k for (s, nn), k in branch.items() if nn == n}
    if m != b:
        diff += 1
        print(f"DIFF main={m} branch={b} :: {n[:160]}")
print("names that differ:", diff)
