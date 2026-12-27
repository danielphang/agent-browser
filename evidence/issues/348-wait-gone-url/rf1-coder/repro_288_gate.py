"""V1-F1 reproduction: run t_abx.py's real check_spinner with abx and the probe log stubbed, so the timing of each
`wait` is set by hand. Case `late`: `wait --url` starts 300 ms after the page's logged pushState (a click slowed by
that much) and ends 40 ms after it. Case `early`: it starts 1000 ms before the push, as in r1-verifier's runs.
Prints check 288's status for each case. No Chrome, no server.

Run from the worktree root: uv run --project abx python <this file>"""
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

os.environ["ABX_IT_BASE"] = tempfile.mkdtemp(prefix="repro288-")
sys.argv = ["t_abx"]
spec = importlib.util.spec_from_file_location("t_abx", Path.cwd() / "stealth-check" / "t_abx.py")
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)

CLICK, PUSH, REMOVED = 1_000_000, 1_002_000, 990_000  # ms on the page's Date.now() clock


def run(url_start):
    seen = {"open": 0, "text": 0}

    def abx(*a, timeout=120, env=None):
        tag = f"spin{seen['open'] - 1}"
        out, t0, t1 = "ok\n", 0, 0
        if a[0] in seen:
            seen[a[0]] += 1
        if a[:2] == ("wait", "--gone") and len(a) == 3:
            t0, t1 = REMOVED - 3000, REMOVED + 40
        elif a[:2] == ("wait", "--url") and len(a) == 3:
            out = f"ok\nurl={t.BASE}/spinner.html?tag={tag}&sort=price title=Flight search\n"
            t0, t1 = url_start, PUSH + 40
        elif a[0] == "text" and seen["text"] % 2:
            out = f'- listitem "overlay removed at {REMOVED}"\n'
        elif a[0] == "text":
            out = f'- listitem "sort clicked at {CLICK}"\n- listitem "url changed at {PUSH}"\n'
        return t.R(a, 0, out, "", t0 / 1000, t1 / 1000)

    t.abx = abx
    t.page_line = lambda *a, **k: {"inputs": 0, "x": {}}
    t.time.sleep = lambda s: None
    t.RESULTS.clear()
    t.check_spinner()
    return next((st, detail) for st, name, detail, _ in t.RESULTS if name == t.ALL_CHECKS[288])


for case, start in (("late", PUSH + 300), ("early", PUSH - 1000)):
    st, detail = run(start)
    print(f"{case}: check 288 {st} — {detail}")
