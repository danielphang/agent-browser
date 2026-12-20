"""r2 verifier #359: run the page check that precedes check_wait_popup in run_checks, then check_wait_popup, in one
Chrome. On the branch that is check_shop; on main 72bf2f98 it is check_wizard. Used through r1-coder/run_check.py:

    run_check.py <tree> <this file>:shop_then_popup     (branch)
    run_check.py <tree> <this file>:wizard_then_popup   (main)"""


def shop_then_popup(t):
    t.check_shop()
    t.check_wait_popup()


def wizard_then_popup(t):
    t.check_wizard()
    t.check_wait_popup()
