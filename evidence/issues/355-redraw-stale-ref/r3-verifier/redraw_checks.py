"""#355 r3 verifier: the issue's reproduction (check_redraw, checks 287 to 290) and the rf2 checks (check_redraw_pointer
and check_redraw_press, 291 to 293) in one run, for the same run on main's abx and on the branch.

    ABX_IT_CDP_PORT=9345 ABX_IT_WEB_PORT=8785 ABX_IT_BASE=<dir> uv run --project <tree>/abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/r3-verifier/redraw_checks.py:run"""


def run(t):
    t.check_redraw()
    t.check_redraw_pointer()
    t.check_redraw_press()
