import ast, collections, re, sys
src = open(sys.argv[1]).read()
labels = next(ast.literal_eval(n.value) for n in ast.parse(src).body
              if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "ALL_CHECKS" for t in n.targets))
calls = collections.Counter(int(m) for m in re.findall(r"check\(ALL_CHECKS\[(\d+)\]", src))
print("labels:", len(labels))
print("duplicate labels:", [k for k, v in collections.Counter(labels).items() if v > 1])
print("literal indices called more than once:", sorted(k for k, v in calls.items() if v > 1))
for i in range(258, len(labels)):
    print(f"{i} calls={calls.get(i, 0)} {labels[i][:90]}")
