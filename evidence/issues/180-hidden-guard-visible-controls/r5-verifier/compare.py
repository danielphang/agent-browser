#!/usr/bin/env python3
"""r5-verifier: compare repro-main.txt and repro-branch.txt row by row. Per target: exit code, line 1 of abx's output,
the page line after the click (url and title: the probe pages' titles log down:, click:, change:, wheel:, hash:), and
the target's snapshot line after the click (checked or not). same = all four equal; branch-better = main refuses
`hidden`/`covered` and the branch presses; MAIN-BETTER = main refuses and the branch presses something else, or main
presses and the branch does not.

    python3 compare.py repro-main.txt repro-branch.txt
"""
import ast, re, sys

ROW = re.compile(r"^RESULT (\S+) '(.*?)': exit=(\d+) out=(\[.*?\]) page=(\[.*?\]) after='(.*)' click_s=([\d.]+)$")


def rows(path):
    out = {}
    for ln in open(path):
        m = ROW.match(ln.rstrip("\n"))
        if m:
            page, name, ex, o, pg, after, s = m.groups()
            o, pg = ast.literal_eval(o), ast.literal_eval(pg)
            after = re.sub(r"\[e\d+\]", "[ref]", after)
            out[(page, name)] = (int(ex), o[0] if o else "", pg[1] if len(pg) > 1 else "", after, float(s))
    return out


main, branch = rows(sys.argv[1]), rows(sys.argv[2])
print(f"# {len(main)} main rows, {len(branch)} branch rows")
counts = {}
for k in main:
    a, b = main[k], branch.get(k)
    if b is None:
        verdict = "MISSING"
    elif a[:4] == b[:4]:
        verdict = "same"
    elif a[0] == 1 and b[0] == 0:
        verdict = "branch-better" if "hidden" in a[1] or "covered" in a[1] else "DIFF"
    else:
        verdict = "MAIN-BETTER"
    counts[verdict] = counts.get(verdict, 0) + 1
    print(f"{k[0]:12} {k[1]!r:26} main: {a[0]} {a[1][:38]:38} {a[2][-60:]:60} | branch: "
          f"{b[0] if b else '-'} {(b[1][:38] if b else ''):38} {(b[2][-60:] if b else ''):60} | {verdict}")
    if b and a[3] != b[3]:
        print(f"{'':40} after main:   {a[3][:110]}\n{'':40} after branch: {b[3][:110]}")
print("# totals: " + ", ".join(f"{v} {n}" for v, n in sorted(counts.items())))
print("# slowest branch click: %.1f s; slowest main click: %.1f s" % (max(v[4] for v in branch.values()),
                                                                     max(v[4] for v in main.values())))
