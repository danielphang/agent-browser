"""Print, per case, the LAST click/type command's exit + first output line and the final URL (r2-verifier)."""
import re, sys
def cases(p):
    out, cur = {}, None
    lines = open(p).read().splitlines()
    for i, l in enumerate(lines):
        m = re.match(r"=== \w+: (\d+) ", l)
        if m: cur = int(m[1]); out[cur] = ["", ""]; continue
        if cur is None: continue
        if l.startswith(("$ abx click", "$ abx type")):
            out[cur][0] = f"{l[2:]} -> {lines[i+1]} {lines[i+2]}"
        if l.startswith("  -> url now:") or l.startswith("  -> page text:"): out[cur][1] = l.strip()[3:]
    return out
a, b = cases(sys.argv[1]), cases(sys.argv[2])
for k in sorted(a):
    print(f"case {k}\n  main:   {a[k][0]}\n          {a[k][1]}\n  branch: {b[k][0]}\n          {b[k][1]}")
