"""Tabulate edge-main-vs-branch.txt: per case, what abx did and where the page saw mousedown, for each run."""
import re, sys
runs, cur, case = {}, None, None
for l in open(sys.argv[1]).read().splitlines():
    if l.startswith('==='):
        cur = l.split(':')[0][4:]
    elif l.startswith('abx page.py') or l.startswith('exit='):
        continue
    elif not l.startswith('  '):
        case = l.split(': viewport=')[0]
    else:
        m = re.match(r'  abx click_node: (.*?); mousedown on (.*?)   \| raw press at the point: mousedown on (.*)', l)
        runs.setdefault(case, {})[cur] = (m.group(1).replace(' (returned None)', ''), m.group(2), m.group(3))
for case, d in runs.items():
    print(case)
    for k, v in d.items():
        print(f"   {k:40s} abx: {v[0][:58]:58s} mousedown {v[1]:8s} raw press {v[2]}")
    ok = all(d[k][1] == d[k.replace('branch-after-fix(working-tree)', 'main-8495ad2')][1] or d[k][1] == d[k][2]
             for k in d if k.startswith('branch-after'))
    print(f"   after fix vs main: {'same as main or where the raw press lands' if ok else 'DIFFERS'}")
