"""Main vs branch: every gating t_abx.py check whose status differs between two runs' results.json.
Usage: python3 compare.py <main results.json> <branch results.json>"""
import json
import sys

main, branch = ({name: status for status, name, *_ in json.load(open(p)) if status != "INFO"} for p in sys.argv[1:3])
print(f"main: {sys.argv[1]}\nbranch: {sys.argv[2]}")
print(f"gating checks: main {len(main)}, branch {len(branch)}")
for name in sorted(main.keys() | branch.keys()):
    if main.get(name) != branch.get(name):
        print(f"{main.get(name, '-'):>13} -> {branch.get(name, '-'):<13} {name}")
worse = [n for n in branch if main.get(n) == "PASS" and branch[n] != "PASS"]
print(f"checks that PASS on main and not on the branch: {worse or 'none'}")
