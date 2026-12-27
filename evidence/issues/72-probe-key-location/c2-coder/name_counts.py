# usage: name_counts.py <t_abx.py> <results.json>: each ALL_CHECKS name not reported exactly once; C13's index and rows; FAIL lines
import ast, json, sys
from collections import Counter
names = next([ast.literal_eval(e) for e in n.value.elts] for n in ast.parse(open(sys.argv[1]).read()).body
             if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
r = json.load(open(sys.argv[2]))
cnt = Counter(nm for _, nm, *_ in r)
c13 = "probe: left Shift/Meta/Control/Alt report location 1, every other key 0 (C13)"
print(f"ALL_CHECKS: {len(names)} names; C13 at [{names.index(c13)}], reported {cnt[c13]}x")
print("C13 rows:", [(s, d[-60:]) for s, nm, d, *_ in r if nm == c13])
print("names reported != once:", [(names.index(n), n[:70], cnt[n]) for n in names if cnt[n] != 1])
print("FAIL lines:", [(nm[:80], d[:140]) for s, nm, d, *_ in r if s == "FAIL"])
print("status counts:", dict(Counter(s for s, *_ in r)))
