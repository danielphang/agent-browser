"""Apply one mutant of fail_unreported() to a scratch copy of t_abx.py.

usage: python3 -I mutants.py <scratch t_abx.py> <mutant>
Each mutant is a looser name match that the issue's prefix suggestion, or a later 'simplification', could bring in."""
import sys

ORIG = "        if name not in reported:\n"
MUTANTS = {
    "none": ORIG,
    "prefix-any": "        if not any(r.startswith(name) for r in reported):\n",
    "prefix-split": "        if name not in {r.split(':')[0] for r in reported} | reported:\n",
    "substring": "        if not any(name in r for r in reported):\n",
    "head-word": "        if name.split(' ')[0] not in {r.split(' ')[0] for r in reported}:\n",
}
path, m = sys.argv[1], sys.argv[2]
src = open(path).read()
if src.count(ORIG) != 1:
    sys.exit("refusing: fail_unreported line not found exactly once")
open(path, "w").write(src.replace(ORIG, MUTANTS[m]))
print(f"mutant {m} applied")
