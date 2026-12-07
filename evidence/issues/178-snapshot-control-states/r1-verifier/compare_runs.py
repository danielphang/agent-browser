"""Compare gating check results of two t_abx.py runs by check name. usage: compare_runs.py <main results.json> <branch results.json>"""
import json, sys
from collections import Counter
def load(p):
    out = {}
    for status, name, *_ in json.load(open(p)):
        if status != "INFO":
            out.setdefault(name, []).append(status)
    return out
m, b = load(sys.argv[1]), load(sys.argv[2])
print("main:", Counter(s for v in m.values() for s in v), " branch:", Counter(s for v in b.values() for s in v))
print("only on branch:", sorted(set(b) - set(m)))
print("only on main:", sorted(set(m) - set(b)))
for k in sorted(set(m) & set(b)):
    if m[k] != b[k]:
        print(f"differs: {k!r}: main={m[k]} branch={b[k]}")
