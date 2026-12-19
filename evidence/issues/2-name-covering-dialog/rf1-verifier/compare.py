"""Usage: python3 compare.py matrix-main.txt matrix-branch.txt [prior-compare.txt] -> one row per page."""
import re, sys
def parse(path):
    pages, cur = {}, None
    for line in open(path):
        line = line.rstrip("\n")
        if line.startswith("=== "):
            cur = pages.setdefault(line[4:], {"lines": []})
        elif cur is not None:
            cur["lines"].append(line)
    for p in pages.values():
        L = p["lines"]
        p["first"] = next((l for l in L if l.startswith(("error:", "usage:", "ok"))
                           and L[L.index(l) - 1].startswith("$ abx click")), "-")
        ref = next((l[len("--- close ref "):] for l in L if l.startswith("--- close ref ")), None)
        if ref:
            after = L[L.index(next(l for l in L if l.startswith("--- follow"))):]
            res = [after[i + 1] for i, l in enumerate(after) if l.startswith("$ abx click") and i + 1 < len(after)]
            log = next((l for l in after if "log:" in l), "")
            p["follow"] = f"close ref {ref} / " + " / ".join(res) + (f" / {log.strip()}" if log.strip() != "log:" else "")
        else:
            p["follow"] = "-"
    return pages
m, b = parse(sys.argv[1]), parse(sys.argv[2])
prior = {}
if len(sys.argv) > 3:
    for l in open(sys.argv[3]):
        if " | " in l and not l.startswith("#"):
            c = l.split(" | ")
            prior[c[0]] = c[2]
print("# page | main first click | branch first click | branch: close ref / its click / retry (/ page log) | vs rf1-coder branch")
diff = changed = 0
for p in sorted(m):
    same = prior.get(p)
    note = "new page" if same is None else ("same" if same.split(" (close: ")[0] == b[p]["first"].split(" (close: ")[0] else "CHANGED")
    changed += note == "CHANGED"
    diff += m[p]["first"].split(" (close")[0] != b[p]["first"].split(" (close")[0]
    print(f'{p} | {m[p]["first"]} | {b[p]["first"]} | {b[p]["follow"]} | {note}')
print(f"# rows={len(m)} branch-differs-from-main={diff} changed-vs-rf1-coder={changed}")
