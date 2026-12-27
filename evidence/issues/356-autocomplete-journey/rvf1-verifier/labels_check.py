"""Map each literal check(ALL_CHECKS[i]) call in t_abx.py to its label and its tag; flag mismatches."""
import ast, re, sys, collections
src = open(sys.argv[1]).read()
tree = ast.parse(src)
labels = next(ast.literal_eval(n.value) for n in tree.body
              if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ALL_CHECKS")
print(f"ALL_CHECKS: {len(labels)} labels, {len(set(labels))} distinct")
calls = collections.defaultdict(list)
for n in ast.walk(tree):
    if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "check" and n.args:
        a = n.args[0]
        if isinstance(a, ast.Subscript) and getattr(a.value, "id", "") == "ALL_CHECKS" and isinstance(a.slice, ast.Constant):
            tag = n.args[3].value if len(n.args) > 3 and isinstance(n.args[3], ast.Constant) else None
            calls[a.slice.value].append((n.lineno, tag))
bad = 0
for i in range(258, len(labels)):
    issue = re.findall(r"\(#(\d+)\)\s*$", labels[i])
    for lineno, tag in calls.get(i, []):
        ok = tag is None or (issue and f"#{issue[-1]}" in tag)
        bad += not ok
        print(f"[{i}] line {lineno} tag={tag!r} label_issue=#{issue[-1] if issue else '?'} {'OK' if ok else 'MISMATCH'} :: {labels[i][:60]}")
    if i not in calls:
        print(f"[{i}] no literal check() call :: {labels[i][:60]}")
dup = {i: c for i, c in calls.items() if len(c) > 1}
print("indices called more than once:", dup or "none")
print("out-of-range indices:", [i for i in calls if i >= len(labels)] or "none")
print("mismatches:", bad)
