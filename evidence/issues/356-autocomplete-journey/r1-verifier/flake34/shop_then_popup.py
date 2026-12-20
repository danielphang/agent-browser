"""#356 r1 verifier: main's order, check_shop (the check before check_wait_popup on main) then check_wait_popup, in
one fresh Chrome. Run with main's tree: run_check.py <main tree> <this file>:run"""


def run(t):
    t.check_shop()
    t.check_wait_popup()
