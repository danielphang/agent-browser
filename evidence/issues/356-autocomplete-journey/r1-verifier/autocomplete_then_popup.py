"""#356 r1 verifier flake repeat: check_autocomplete (this PR's new check) then check_wait_popup, the order t_abx.py
runs them, in one fresh Chrome. Run with run_check.py: <worktree> <this file>:run"""


def run(t):
    t.check_autocomplete()
    t.check_wait_popup()
