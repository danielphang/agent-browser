import re, subprocess, sys
d = subprocess.run(["git", "diff", "-U0", "2b79b0a9", "HEAD", "--", "stealth-check/t_abx.py"], capture_output=True, text=True).stdout
rem = [l[1:] for l in d.splitlines() if l.startswith("-") and not l.startswith("---")]
add = [l[1:] for l in d.splitlines() if l.startswith("+") and not l.startswith("+++")]
def norm(s):
    s = s.replace("urllib.request.urlopen(", "DIRECT.open(").replace(", proxy=None)", ")")
    return re.sub(r"\s+", "", s)
nr, na = [norm(x) for x in rem], [norm(x) for x in add]
print(f"removed {len(rem)} lines, added {len(add)} lines")
left = list(na)
unmatched = []
for r, raw in zip(nr, rem):
    if r in left: left.remove(r)
    else: unmatched.append(raw)
print(f"removed lines with no added line equal after (urlopen->DIRECT.open, drop ', proxy=None', drop whitespace): {len(unmatched)}")
for u in unmatched: print("  -", u)
print(f"added lines with no removed counterpart: {len(left)}")
for a in add:
    if norm(a) in left: print("  +", a); left.remove(norm(a))
