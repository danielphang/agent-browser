"""Apply one named mutation to a scratch copy of t_abx.py (to see whether abx/tests/test_it_status.py notices).

usage: python3 -I mutate.py <t_abx.py> <orig t_abx.py> prefix|lenient|nocall|none"""
import sys

path, orig, which = sys.argv[1:4]
src = open(orig).read()
subs = {
    "prefix": ("        if name not in reported:\n",
               "        if not any(r.startswith(name) for r in reported):\n"),
    "lenient": ('            record("FAIL", name, "not reported: nothing in the run checked it", "#270")\n',
                '            check(name, False, "not reported: nothing in the run checked it", "#270")\n'),
    "nocall": ("    fail_unreported()\n    return exit_code(RESULTS)\n", "    return exit_code(RESULTS)\n"),
    "none": ("", ""),
}
old, new = subs[which]
if old and src.count(old) != 1:
    sys.exit(f"mutation {which}: anchor found {src.count(old)} times")
open(path, "w").write(src.replace(old, new, 1) if old else src)
print(f"mutation {which} applied")
