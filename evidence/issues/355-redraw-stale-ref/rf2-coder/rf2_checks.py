"""#355 rf2: t_abx.py's check_redraw_pointer and check_redraw_press in one run (checks 291 to 293).

    ABX_IT_CDP_PORT=9344 ABX_IT_WEB_PORT=8784 ABX_IT_BASE=<dir> uv run --project <tree>/abx python \
        evidence/issues/355-redraw-stale-ref/r1-coder/run_check.py <tree> \
        evidence/issues/355-redraw-stale-ref/rf2-coder/rf2_checks.py:both"""


def both(t):
    t.check_redraw_pointer()
    t.check_redraw_press()
