"""#279 GK5-1: main and this branch each gave ALL_CHECKS[186] to their own check, so #279's check passes its name as
text. If a merge puts that name ahead of main's names, main's ALL_CHECKS[186] reads it too, which test_it_check_ids
does not see: here a name read by index and a name passed as text each count as one call site."""
import ast
from collections import Counter
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"


def test_no_check_name_has_two_call_sites_by_index_or_text():
    tree = ast.parse(HARNESS.read_text())
    names = next(ast.literal_eval(n.value) for n in tree.body
                 if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
    by_index = [names[n.slice.value] for n in ast.walk(tree) if isinstance(n, ast.Subscript)
                and getattr(n.value, "id", None) == "ALL_CHECKS" and isinstance(n.slice, ast.Constant)]
    by_text = [n.args[0].value for n in ast.walk(tree) if isinstance(n, ast.Call)
               and getattr(n.func, "id", None) == "check" and n.args and isinstance(n.args[0], ast.Constant)
               and n.args[0].value in names]
    assert {name: k for name, k in Counter(by_index + by_text).items() if k > 1} == {}
