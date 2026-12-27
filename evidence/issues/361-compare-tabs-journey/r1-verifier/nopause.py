"""Run t_abx.py's check_tabs_journey (#361) with no 1 s pause after each command, as an agent issues them back to back.

    ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2 uv run --project abx python \
        evidence/issues/361-compare-tabs-journey/r1-coder/run_check.py . \
        evidence/issues/361-compare-tabs-journey/r1-verifier/nopause.py:run

The journey's `step` sleeps 1.0 s after each command so the focus check can read the front app 0.7 to 1.0 s later.
This swaps t_abx's `time` module for one whose sleep(1.0) returns at once; every other sleep (the focus monitor's
0.1 s, wait_for's 0.25 s) still sleeps. The harness's own sleep(1.0) in restore_front_if_chrome also returns at once,
which matters only when the test Chrome is frontmost (never on a locked screen). The focus check (280) is meaningless
here: with no pause, the 0.7 to 1.0 s window falls inside the next command."""
import time as real_time


class NoPause:
    def __getattr__(self, name):
        return getattr(real_time, name)

    @staticmethod
    def sleep(s):
        if s != 1.0:
            real_time.sleep(s)


def run(t):
    t.time = NoPause()
    t.check_tabs_journey()
