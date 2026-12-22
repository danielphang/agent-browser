"""r1 verifier (#354): main vs branch on the same reproduction (proof.py). Refs are normalised ([eN]); in the branch's
snapshots each grid/treegrid/table line that carries a range is undone the way main prints it: the range is cut, and in
the default snapshot (where main lists no grid) the line goes and its contents move one level up. What is left must equal
main's output. Run: python3 compare.py proof-main/results.jsonl proof-branch/results.jsonl"""
import json, re, sys

RANGE = re.compile(r'^(\s*)- (grid|treegrid|table) "[^"]*" \((?:.*, )?(?:rows [^)]* of [^)]*|\d+ rows)\) \[')


def norm(s):
    return re.sub(r"\[(f\d+)?e\d+\]", "[eN]", s or "").rstrip("\n")


def undo(out, keep_line):
    res, cuts = [], []  # cuts = depths of the removed grid lines that enclose this line
    for ln in out.splitlines():
        d = (len(ln) - len(ln.lstrip(" "))) // 2
        while cuts and d <= cuts[-1]:
            cuts.pop()
        if RANGE.match(ln):
            if keep_line:
                res.append(re.sub(r" \((?:.*, )?(?:rows [^)]* of [^)]*|\d+ rows)\)", "", ln, count=1))
                continue
            cuts.append(d)
            continue
        res.append(ln[2 * len(cuts):])
    return "\n".join(res)


main = [json.loads(l) for l in open(sys.argv[1])]
branch = [json.loads(l) for l in open(sys.argv[2])]
bad = 0
for m, b in zip(main, branch):
    assert m["step"] == b["step"]
    print(f"== {b['step']} {b.get('tag', '')}")
    print("   exits main", m["exits"], "branch", b["exits"])
    for k in ("grid_before", "grid_after", "grid", "all_grid"):
        if k in b:
            print(f"   {k}: main {m[k]} | branch {b[k]}")
    for k in ("expected_before", "expected_after", "expected"):
        if k in b:
            print(f"   {k} (page DOM): {b[k]}")
    if "snapshot_s" in b:
        print(f"   snapshot wall s: main {m['snapshot_s']} | branch {b['snapshot_s']}; chars main {m['out_chars']} | branch {b['out_chars']}")
    for k in ("snapshot_before", "snapshot_after", "snapshot", "text", "find"):
        if k in b:
            same = norm(undo(b[k], k == "find" and False)) == norm(m[k])
            if k == "text":
                same = norm(b[k]) == norm(m[k])
            print(f"   {k}: branch with ranges undone == main: {same}")
            bad += not same
            if not same:
                import difflib
                print("\n".join("     " + x for x in difflib.unified_diff(norm(m[k]).splitlines(),
                      norm(undo(b[k], False)).splitlines(), "main", "branch-undone", lineterm="", n=1)))
print("mismatches:", bad)
