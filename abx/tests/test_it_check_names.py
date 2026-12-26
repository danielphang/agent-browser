"""#374: a branch's check read its name as ALL_CHECKS[219]. Each merge of main put new names ahead of the branch's own,
so [219] became another check's name and the branch's name went unreported. A check() call in stealth-check/t_abx.py
that passes its name as text keeps it through any merge that adds names to ALL_CHECKS."""
import ast
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"
TREE = ast.parse(HARNESS.read_text())
NAMES = next(n.value for n in TREE.body
             if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")


def test_nothing_reads_all_checks_by_position():
    reads = [n.lineno for n in ast.walk(TREE)
             if isinstance(n, ast.Subscript) and getattr(n.value, "id", None) == "ALL_CHECKS"]
    assert reads == []


def test_every_all_checks_name_is_written_outside_the_list():
    outside = {n.value for n in ast.walk(TREE) if isinstance(n, ast.Constant) and isinstance(n.value, str)
               and not NAMES.lineno <= n.lineno <= NAMES.end_lineno}
    assert [e.value for e in NAMES.elts if e.value not in outside] == []
