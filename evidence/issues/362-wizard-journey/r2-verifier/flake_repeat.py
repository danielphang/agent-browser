"""r2 verifier: repeat the #34 wait-popup check that failed once in integration.txt (line 198), in the order the full
run uses (check_wizard, then check_wait_popup), one fresh Chrome and server per invocation, lane A2 ports:

    ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2 uv run --project abx python \
        evidence/issues/362-wizard-journey/r1-coder/run_check.py . <this file>:wizard_then_wait_popup"""


def wizard_then_wait_popup(t):
    t.check_wizard()
    t.check_wait_popup()
