"""Compare the builds of rf1-coder/repro.txt case by case: exit code and every stdout/stderr line.

    python3 compare.py repro.txt main after before
"""
import re
import sys

text, names = open(sys.argv[1]).read(), sys.argv[2:]
cases = {}
for build, case, body in re.findall(r"^\[(\w+)\] (.+?)\n(.*?)(?=^\[\w+\] |^after cleanup)", text, re.S | re.M):
    lines = [ln.strip() for ln in body.splitlines() if ln.strip().startswith(("exit=", "stdout:", "stderr:"))]
    cases.setdefault(case, {})[build] = [re.sub(r" seconds=[\d.]+", "", ln) for ln in lines]
for case, runs in cases.items():
    ref = runs[names[0]]
    same = [n for n in names[1:] if runs[n] == ref]
    print(f"{case}: " + ("same in " + ", ".join(names) if len(same) == len(names) - 1 else
                         "; ".join(f"{n} {'same as' if runs[n] == ref else 'differs from'} {names[0]}" for n in names[1:])))
    for n in names[1:]:
        if runs[n] != ref:
            for a, b in zip(ref, runs[n]):
                if a != b:
                    print(f"    {names[0]}: {a}\n    {n}: {b}")
            if len(ref) != len(runs[n]):
                print(f"    {names[0]} has {len(ref)} lines, {n} has {len(runs[n])}")
