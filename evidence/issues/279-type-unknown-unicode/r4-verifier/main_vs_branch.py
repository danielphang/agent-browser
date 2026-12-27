"""Compare two t_abx.py outputs by check name: gating status (PASS/FAIL/NOT-EXERCISED) per name, INFO lines ignored."""
import re, sys
from collections import defaultdict
def load(p):
    st = defaultdict(list)
    for line in open(p, encoding="utf-8", errors="replace"):
        m = re.match(r"^(PASS|FAIL|NOT-EXERCISED) (.*?) — ", line)
        if m:
            st[m.group(2)].append(m.group(1))
    summ = [l.strip() for l in open(p, encoding="utf-8", errors="replace") if l.startswith(("SUMMARY", "exit=", "elapsed_s="))]
    return st, summ
m, ms = load(sys.argv[1]); b, bs = load(sys.argv[2])
print("main:", ms); print("branch:", bs)
print("main gating names:", len(m), " branch gating names:", len(b))
print("only on branch:", {k: v for k, v in b.items() if k not in m})
print("only on main:", {k: v for k, v in m.items() if k not in b})
print("status differs (main -> branch):", {k: (m[k], b[k]) for k in m if k in b and sorted(set(m[k])) != sorted(set(b[k]))})
print("PASS on main, not all PASS on branch:", [k for k in m if set(m[k]) == {"PASS"} and k in b and set(b[k]) != {"PASS"}])
print("FAIL lines main:", sorted(k for k in m if "FAIL" in m[k]))
print("FAIL lines branch:", sorted(k for k in b if "FAIL" in b[k]))
print("names reported more than once, branch:", {k: len(v) for k, v in b.items() if len(v) > 1})
print("names reported more than once, main:", {k: len(v) for k, v in m.items() if len(v) > 1})
print("not-exercised on both:", sorted(k for k in m if "NOT-EXERCISED" in m[k] and "NOT-EXERCISED" in b.get(k, [])))
