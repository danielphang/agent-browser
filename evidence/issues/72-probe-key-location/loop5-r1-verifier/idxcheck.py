import ast, re, sys
src = open(sys.argv[1]).read()
tree = ast.parse(src)
for node in tree.body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "ALL_CHECKS":
        checks = [ast.literal_eval(e) for e in node.value.elts]
print("ALL_CHECKS entries:", len(checks))
print("duplicates:", [c for c in set(checks) if checks.count(c) > 1])
uses = [(int(m.group(1)), src[:m.start()].count("\n") + 1) for m in re.finditer(r"ALL_CHECKS\[(\d+)\]", src)]
print("ALL_CHECKS[n] literal uses:", len(uses))
idx = [i for i, _ in uses]
print("index used twice:", sorted({i for i in idx if idx.count(i) > 1}))
for i, line in uses:
    if "C13" in checks[i] or "location" in checks[i]:
        print(f"line {line}: ALL_CHECKS[{i}] = {checks[i]!r}")
c13 = [i for i, c in enumerate(checks) if "(C13)" in c]
print("C13 string at index:", c13)
