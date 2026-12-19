"""rvf1 verifier for #274 (RV2 ruling): run the trimmed test_required_and_invalid_fields_are_marked at HEAD against
mutants of page.py's state filter. Mutants 1-2 must fail. Mutant 3 prints any token other than "false"; only the
removed Notes node (invalid "spelling") caught it, so it shows exactly what coverage RV2 gave up.
usage: cd abx && uv run python <this file>"""
import sys
sys.path.insert(0, "tests")
from abx import page
import test_snapshot as t

STATES, EXTRA = page.STATES, page._extra


def run(label):
    try:
        t.test_required_and_invalid_fields_are_marked()
        print(f"{label}: test PASSED")
    except AssertionError:
        print(f"{label}: test FAILED")
    page.STATES, page._extra = STATES, EXTRA


def extra_where(is_set):
    def f(node):
        props = {p["name"]: p["value"].get("value") for p in node.get("properties", [])}
        states = [s for s in page.STATES if is_set(props.get(s))]
        return f' ({", ".join(states)})' if states else ""
    return f


run("unmutated")
page.STATES = tuple(s for s in STATES if s not in ("required", "invalid"))
run("mutant 1, required/invalid dropped from STATES (expect FAILED)")
page._extra = extra_where(lambda v: v not in (None, False))
run('mutant 2, invalid "false" counts as set (expect FAILED)')
page._extra = extra_where(lambda v: v not in (None, False, "false"))
run('mutant 3, any token but "false" counts as set, e.g. "spelling" (caught only by the removed Notes node)')
