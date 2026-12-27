"""For each ALL_CHECKS label 258..end, list the run's result lines whose text starts with the full label, with the tag."""
import ast, re, sys
src = open(sys.argv[1]).read()
labels = next(ast.literal_eval(n.value) for n in ast.parse(src).body
              if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ALL_CHECKS")
lines = open(sys.argv[2]).read().splitlines()
res = [(k + 1, l) for k, l in enumerate(lines) if re.match(r"(PASS|FAIL|NOT-EXERCISED) ", l)]
ok = True
for i in range(258, len(labels)):
    hits = [(n, l.split(" ", 1)[0], l.rsplit("[", 1)[-1].rstrip("]")) for n, l in res
            if l.split(" ", 1)[1].startswith(labels[i] + " ")]
    want = re.findall(r"\(#(\d+)\)\s*$", labels[i])[-1]
    good = len(hits) == 1 and f"#{want}" in hits[0][2]
    ok &= good
    print(i, f"#{want}", hits, "OK" if good else "BAD")
print("all labels reported:", sum(1 for lab in labels if any(l.split(' ', 1)[1].startswith(lab + ' ') for _, l in res)), "of", len(labels))
print("FAIL lines:", [f"{n}: {l[:140]}" for n, l in res if l.startswith("FAIL")])
print("NOT-EXERCISED lines:", len([1 for _, l in res if l.startswith("NOT-EXERCISED")]))
print("PASS lines:", len([1 for _, l in res if l.startswith("PASS")]))
print("RESULT", "OK" if ok else "BAD")
