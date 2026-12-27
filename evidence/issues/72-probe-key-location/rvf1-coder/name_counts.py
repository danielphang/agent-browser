# usage: python3 -I name_counts.py <t_abx.py> <results.json>...
import ast, json, sys
from collections import Counter
t = ast.parse(open(sys.argv[1]).read())
names = ast.literal_eval(next(n.value for n in t.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ALL_CHECKS"))
print("ALL_CHECKS entries:", len(names))
for p in sys.argv[2:]:
    r = json.load(open(p))
    cnt = Counter(row[1] for row in r)
    print(p)
    for i in (217, 218, 219):
        print(f"  [{i}] reported {cnt[names[i]]}x {[row[0] for row in r if row[1] == names[i]]} {names[i][:70]!r}")
    print("  names reported != once:", [(names.index(n), n[:70], cnt[n]) for n in names if cnt[n] != 1])
