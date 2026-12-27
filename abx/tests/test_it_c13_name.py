"""#72 G5-1: C13's check() read its name as ALL_CHECKS[219]. Main's #346 appended three names, git kept [219], and C13
would have reported under #346's first range name. A call that passes C13's name as text keeps it through any merge
that adds names to ALL_CHECKS."""
import ast
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"
C13 = "probe: left Shift/Meta/Control/Alt report location 1, every other key 0 (C13)"


def test_c13_is_reported_by_one_check_call_that_passes_its_name_as_text():
    tree = ast.parse(HARNESS.read_text())
    names = next([e.value for e in n.value.elts] for n in tree.body
                 if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
    firsts = [n.args[0] for n in ast.walk(tree)
              if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "check" and n.args]
    by_text = [a for a in firsts if isinstance(a, ast.Constant) and a.value == C13]
    by_index = [a for a in firsts if isinstance(a, ast.Subscript) and getattr(a.value, "id", None) == "ALL_CHECKS"
                and isinstance(a.slice, ast.Constant) and names[a.slice.value] == C13]
    assert C13 in names
    assert (len(by_text), len(by_index)) == (1, 0)
