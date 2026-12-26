"""R2: with reads as slow as a 16 000-element page's (0.9 s, rf1-coder/bench/summary.txt) and the default 15 s
timeout, when does `wait --ref --state enabled` return for a button enabled 2 s in? Uses the unit tests' fake Chrome
(abx/tests/test_wait_state.py), which records each AX read's start."""
import sys
sys.path.insert(0, "abx/tests")
import pathlib, tempfile
from test_wait_state import Chrome, ax, page, wait

with tempfile.TemporaryDirectory() as d:
    c = Chrome(page(ax("button", "Continue", disabled=True)), page(ax("button", "Continue")), at=2.0, ax_secs=0.9)
    t0 = c.change - 2.0
    code, out, secs = wait(pathlib.Path(d), c, "--ref", "e12", "--state", "enabled")
    print(f"exit={code} out={out.splitlines()[0]!r} returned_after={secs:.2f}s change_at=2.0s "
          f"ax_read_starts={[round(s - t0, 2) for s, _ in c.ax_reads]}")
