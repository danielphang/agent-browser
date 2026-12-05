import re, sys
def parse(p):
    d = {}
    for ln in open(p):
        m = re.match(r'^(PASS|FAIL|NOT-EXERCISED) (.*?) — ', ln)
        if m: d.setdefault(m.group(2), []).append(m.group(1))
    return d
m, b = parse(sys.argv[1]), parse(sys.argv[2])
print(f"main: {sum(v.count('PASS') for v in m.values())} PASS, {sum(v.count('FAIL') for v in m.values())} FAIL; "
      f"branch: {sum(v.count('PASS') for v in b.values())} PASS, {sum(v.count('FAIL') for v in b.values())} FAIL")
print("PASS on main, not PASS on branch (regressions):", [k for k in m if 'PASS' in m[k] and b.get(k) != m[k]] or "none")
print("only on branch:", [(k, b[k]) for k in b if k not in m] or "none")
print("only on main:", [k for k in m if k not in b] or "none")
print("NOT-EXERCISED on both:", [k for k in m if 'NOT-EXERCISED' in m[k] and 'NOT-EXERCISED' in b.get(k, [])])
