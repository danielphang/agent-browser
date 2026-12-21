"""#355 rvf1: t_abx.py's four redraw check functions in one run (checks 287 to 294).

    ABX_IT_CDP_PORT=9341 ABX_IT_WEB_PORT=8781 ABX_IT_BASE=<dir> uv run --project <tree>/abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/rvf1-coder/redraw_checks.py:run"""


def run(t):
    t.check_redraw()
    t.check_redraw_pointer()
    t.check_redraw_press()
    t.check_redraw_press_load()
