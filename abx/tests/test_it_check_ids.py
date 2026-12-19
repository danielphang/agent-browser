"""#17 G4-1: this branch and main each reported their own new integration checks as ALL_CHECKS[43] and [44]. The merge
rule's only test gate is the unit suite, so two call sites in stealth-check/t_abx.py naming one check fail here."""
import ast
from collections import Counter
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"


def test_no_two_call_sites_report_the_same_check():
    used = Counter(node.slice.value for node in ast.walk(ast.parse(HARNESS.read_text()))
                   if isinstance(node, ast.Subscript) and getattr(node.value, "id", None) == "ALL_CHECKS"
                   and isinstance(node.slice, ast.Constant))
    assert {i: n for i, n in used.items() if n > 1} == {}
