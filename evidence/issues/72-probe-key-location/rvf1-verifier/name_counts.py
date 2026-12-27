# usage: name_counts.py <t_abx.py> <run folder>...
# Per run: status of ALL_CHECKS[217], [218], [219] and how many times each is reported; every ALL_CHECKS name not reported exactly once; FAIL lines.
import ast, json, sys
from collections import Counter
names = next([ast.literal_eval(e) for e in n.value.elts] for n in ast.parse(open(sys.argv[1]).read()).body
             if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
for d in sys.argv[2:]:
    r = json.load(open(f"{d}/results.json"))
    cnt = Counter(nm for _, nm, *_ in r)
    st = {}
    for s, nm, *_ in r: st.setdefault(nm, []).append(s)
    print(d)
    for i in (217, 218, 219):
        print(f"  [{i}] reported {cnt[names[i]]}x status={st.get(names[i])} {names[i][:70]!r}")
    print("  names reported != once:", [(names.index(n), n[:60], cnt[n]) for n in names if cnt[n] != 1])
    print("  FAIL:", [(nm[:80], dt[:140]) for s, nm, dt, *_ in r if s == "FAIL"])
