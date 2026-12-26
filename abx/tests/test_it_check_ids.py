"""#17 G4-1: this branch and main each reported their own new integration checks as ALL_CHECKS[43] and [44]. The merge
rule's only test gate is the unit suite, so two call sites in stealth-check/t_abx.py naming one check fail here."""
import ast
from collections import Counter
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"


def test_no_two_call_sites_report_the_same_check():
    tree = ast.parse(HARNESS.read_text())
    names = {e.value for n in tree.body
             if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS" for e in n.value.elts}
    sites = [n.args[0] for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "check"
             and n.args] + [e for n in ast.walk(tree) if isinstance(n, ast.Tuple) for e in n.elts]
    used = Counter(s.value for s in sites if isinstance(s, ast.Constant) and s.value in names)
    assert {name: n for name, n in used.items() if n > 1} == {}
