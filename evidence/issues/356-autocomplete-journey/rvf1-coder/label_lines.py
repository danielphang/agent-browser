import ast, re, sys
src = open(sys.argv[1]).read()
labels = next(ast.literal_eval(n.value) for n in ast.parse(src).body
              if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "ALL_CHECKS" for t in n.targets))
lines = open(sys.argv[2]).read().splitlines()
for i in range(258, len(labels)):
    hits = [(k + 1, l.split()[0], l.rsplit("[", 1)[-1].rstrip("]")) for k, l in enumerate(lines)
            if re.match(r"(PASS|FAIL|NOT-EXERCISED) ", l) and l.split(" ", 1)[1].startswith(labels[i][:60])]
    print(i, hits)
print("guard FAILs naming an unreported label:", [l[:120] for l in lines if l.startswith("FAIL") and "not reported" in l])
