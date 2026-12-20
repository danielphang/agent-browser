"""#165 c2 coder: pair each forced point's main and branch rows in edges.txt (same tool, same dpr, same case order) and
print one line per case: what abx did on main, on the branch, and where a raw press at the point landed."""
import re
import sys

sections, cur = {}, None
for line in open(sys.argv[1]):
    if m := re.match(r"### (\S+) dpr (\d) (main|branch)", line):
        cur = sections.setdefault((m[1], m[2]), {}).setdefault(m[3], [])
    elif cur is not None and line.startswith("  abx click_node:"):
        abx, raw = line.split("| raw press at the point:")
        result, _, downs = abx.partition("; mousedown")
        cur.append((result.replace("  abx click_node: ", "").strip(), downs.split(" on ")[-1].strip(), raw.strip()))
    elif cur is not None and ": " in line and not line.startswith(("abx page.py", "exit=")):
        cur.append(line.split(":")[0].strip())
same = differ = 0
for (tool, dpr), both in sections.items():
    names = [x for x in both["main"] if isinstance(x, str)]
    rows = {w: [x for x in both[w] if isinstance(x, tuple)] for w in both}
    for name, mrow, brow in zip(names, rows["main"], rows["branch"]):
        ok = mrow[:2] == brow[:2]
        same, differ = same + ok, differ + (not ok)
        print(f"{'same' if ok else 'DIFF'} | {tool} dpr {dpr} | {name[:70]} | main: {mrow[0][:40]} {mrow[1]} | "
              f"branch: {brow[0][:40]} {brow[1]} | raw: {brow[2]}")
print(f"{same} cases the same on main and the branch, {differ} differ")
