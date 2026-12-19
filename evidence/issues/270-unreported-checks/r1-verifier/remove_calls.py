"""Remove the given check_* calls (whole `    check_x()` lines) from run_checks in a scratch copy of t_abx.py.

usage: python3 -I remove_calls.py <t_abx.py> name [name ...]   (edits the file in place; refuses if any is missing)"""
import sys

path, names = sys.argv[1], sys.argv[2:]
lines = open(path).read().splitlines(keepends=True)
targets = {f"    {n}()\n" for n in names}
kept = [ln for ln in lines if ln not in targets]
missing = [n for n in names if f"    {n}()\n" not in lines]
if missing or len(lines) - len(kept) != len(names):
    sys.exit(f"refusing: missing={missing} removed={len(lines) - len(kept)} wanted={len(names)}")
open(path, "w").write("".join(kept))
print(f"removed {len(names)} calls from {path}")
