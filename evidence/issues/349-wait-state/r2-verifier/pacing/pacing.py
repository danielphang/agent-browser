"""Verifier r2 (#349): when does `wait --ref` read the AX tree, before and after the rf1 fix? Uses the unit tests' fake
Chrome (abx/tests/test_wait_state.py) with each read taking R = 0.1 s, a node that stays disabled (so every wait times
out) or that is enabled at a set time. Prints, per case: the read start times (s from the wait's start), the busy time,
busy / wait time, the exit code and the wait's length. usage: uv run --project <abx> python pacing.py <abx dir> <label>"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(sys.argv[1], "tests"))
import test_wait_state as t  # noqa: E402

R = 0.1
LABEL = sys.argv[2]
cases = [("timeout", n, None) for n in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0)] + \
        [("enabled_at", 3.0, at) for at in (1.2, 2.0, 2.5, 2.9)]
for kind, timeout, at in cases:
    before = t.page(t.ax("button", "Continue", disabled=True))
    after = t.page(t.ax("button", "Continue")) if at is not None else None
    chrome = t.Chrome(before, after, at=at or 0.0, ax_secs=R)
    t0 = chrome.change - (at or 0.0)
    with tempfile.TemporaryDirectory() as d:
        code, out, secs = t.wait(d, chrome, "--ref", "e12", "--state", "enabled",
                                 "--timeout", f"{timeout:g}")
    starts = [round(s - t0, 2) for s, _ in chrome.ax_reads]
    busy = sum(e - s for s, e in chrome.ax_reads)
    print(f"{LABEL}\tR={R}\ttimeout={timeout:g}\tchange_at={at}\treads={len(starts)}\tstarts={starts}\t"
          f"busy={busy:.2f}s\tbusy/wait={busy / secs:.2f}\texit={code}\twait={secs:.2f}s")
