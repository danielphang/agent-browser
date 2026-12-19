"""Compare gating check results of two t_abx.py stdout logs by check name (text before ' — ').
usage: python3 compare_text_runs.py <main log> <branch log>"""
import re, sys
from collections import Counter
def load(p):
    out = {}
    for ln in open(p, encoding="utf-8", errors="replace"):
        m = re.match(r"(PASS|FAIL|NOT EXERCISED|NOT-EXERCISED) (.*?)( — |$)", ln.rstrip("\n"))
        if m:
            out.setdefault(m.group(2), []).append(m.group(1))
    return out
m, b = load(sys.argv[1]), load(sys.argv[2])
print("main:", dict(Counter(s for v in m.values() for s in v)), " branch:", dict(Counter(s for v in b.values() for s in v)))
print("only on branch:", sorted(set(b) - set(m)))
print("only on main:", sorted(set(m) - set(b)))
print("pass on main, not pass on branch:", sorted(k for k in set(m) & set(b) if "PASS" in m[k] and "PASS" not in b[k]))
print("not pass on main, pass on branch:", sorted(k for k in set(m) & set(b) if "PASS" not in m[k] and "PASS" in b[k]))
print("FAIL on main:", sorted(k for k, v in m.items() if "FAIL" in v))
print("FAIL on branch:", sorted(k for k, v in b.items() if "FAIL" in v))
