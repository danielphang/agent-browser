"""Summarise RESULTS rows of the r1 verifier's main and branch repro files: per field, (exit, first line, value after,
events the page saw). usage: summarize.py <main.txt> <branch.txt>"""
import ast, re, sys
from collections import defaultdict


def rows(path):
    text = open(path).read()
    out = defaultdict(list)
    for line in text.split("RESULTS\n", 1)[1].splitlines():
        if line.startswith("("):
            name, _, code, first, value, ev = ast.literal_eval(line)
            ev = ev or ""
            if "@" in ev:  # the coder's page lists each event: count them
                ev = f"{ev.count('mousedown@')} mousedown, {ev.count('keydown@')} keydown"
            out[name].append((code, re.sub(r"\be\d+|f\d+e\d+", "<ref>", first[0]), value, ev))
    return text.splitlines()[0], out


for path in sys.argv[1:]:
    head, out = rows(path)
    print(f"## {path.rsplit('/', 1)[-1]}: {head.lstrip('# ')}")
    for name, rs in out.items():
        print(name)
        for r in rs:
            print("  ", r)
