"""Compare the FAIL `not reported` rows of a t_abx.py run with the ALL_CHECKS names the removed calls report.

usage: python3 -I unreported.py <t_abx.py> <results.json>
Expected: ALL_CHECKS[146..175] (check_upload) and ALL_CHECKS[42] (check_focus)."""
import ast
import json
import sys
from collections import Counter

tree = ast.parse(open(sys.argv[1]).read())
allc = next(ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
rows = json.load(open(sys.argv[2]))
unreported = [n for st, n, d, des in rows if st == "FAIL" and d.startswith("not reported:")]
expected = allc[146:176] + [allc[42]]
print("statuses:", dict(Counter(st for st, *_ in rows)))
print("FAIL rows:", sum(st == "FAIL" for st, *_ in rows), "of which `not reported`:", len(unreported))
print("other FAIL rows:", [n for st, n, d, _ in rows if st == "FAIL" and not d.startswith("not reported:")])
print("expected (ALL_CHECKS[146:176] + [42]):", len(expected))
print("unreported == expected:", sorted(unreported) == sorted(expected))
print("missing from unreported:", sorted(set(expected) - set(unreported)))
print("unexpected in unreported:", sorted(set(unreported) - set(expected)))
print("ALL_CHECKS[42] row:", [(st, d) for st, n, d, _ in rows if n == allc[42]])
