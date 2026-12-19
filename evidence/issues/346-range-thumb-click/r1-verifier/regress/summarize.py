"""Summarize a check_range_thumb output file (t_abx's PASS/FAIL lines for #346): per range, the value after each click
and whether the mousedown lay inside the thumb box.  python3 summarize.py <file>"""
import ast
import re
import sys

text = open(sys.argv[1]).read()
first = re.search(r"exits 0, and the next snapshot.*? — runs=(\[.*?\])\s*\[", text, re.S)
third = re.search(r"inside the range's thumb box.*? — runs=(\[.*?\])\s*\[", text, re.S)
runs, pts = ast.literal_eval(first[1]), ast.literal_eval(third[1])
by = {}
for (load, name, exits, after, events), (_, _, thumb, downs) in zip(runs, pts):
    x, y, w, h = thumb
    inside = len(downs) == 1 and downs[0][2] is True and x <= downs[0][0] < x + w and y <= downs[0][1] < y + h
    by.setdefault(name, []).append((after[0] if after else None, exits == [0, 0, 0, 0], inside))
start = {"Min price": "0", "Mid price": "500", "Max price": "1000", "Volume": "250", "Budget": "750"}
tot = ch = ins = ok = 0
for name, rs in by.items():
    c = sum(a != start[name] for a, _, _ in rs)
    tot, ch, ins, ok = tot + len(rs), ch + c, ins + sum(i for *_, i in rs), ok + sum(e for _, e, _ in rs)
    print(f"{name:10} start={start[name]:>4} after={[a for a, _, _ in rs]} changed {c} of {len(rs)}; "
          f"press inside thumb {sum(i for *_, i in rs)} of {len(rs)}")
print(f"total: value changed in {ch} of {tot}; all four commands exit 0 in {ok} of {tot}; one trusted press inside the "
      f"thumb in {ins} of {tot}")
