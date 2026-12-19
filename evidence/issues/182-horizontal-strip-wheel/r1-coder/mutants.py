#!/usr/bin/env python3
"""#182: break one rule of the sideways-strip fix at a time in abx/abx/page.py and run tests/test_strip_click.py.
Each mutant must fail at least one test. Restores page.py after each. Run from the worktree root:

    python3 evidence/issues/182-horizontal-strip-wheel/r1-coder/mutants.py
"""
import subprocess
from pathlib import Path

PAGE = Path("abx/abx/page.py")
MUTANTS = {
    "M1 sideways wheel sends deltaY": ("sideways=True)", "sideways=False)"),
    "M2 no vertical-first rule": ("if cut and 0 <= py < vh and all(r[1] <= py < r[1] + r[3] for r in clips):",
                                  "if cut:"),
    "M3 strip's whole box, not its on-screen part": ("not max(strip[0], 0) <= px < min(strip[0] + strip[2], vw)",
                                                     "not strip[0] <= px < strip[0] + strip[2]"),
    "M4 strip rect not offset by the frame's origin": ("return [sc[0] + ox, sc[1] + oy, sc[2], sc[3]]",
                                                       "return [sc[0], sc[1], sc[2], sc[3]]"),
    "M5 no on-screen guard before the sideways wheel": ("if right - left <= 10 or not top <= py < bottom:",
                                                        "if False:"),
    "M6 pointer not moved onto the strip": ("if not (left <= mx < right and top <= my < bottom):", "if False:"),
    "M7 press allowed while the strip cuts the point off": ("and not out and not cut:", "and not out:"),
}
src = PAGE.read_text()
try:
    for name, (old, new) in MUTANTS.items():
        assert src.count(old) == 1, name
        PAGE.write_text(src.replace(old, new))
        r = subprocess.run(["uv", "run", "pytest", "-q", "tests/test_strip_click.py"], cwd="abx", capture_output=True,
                           text=True)
        failed = [ln.split("::")[1].split(" ")[0] for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
        print(f"{name}: exit={r.returncode} {r.stdout.strip().splitlines()[-1]}")
        for f in failed:
            print(f"    FAILED {f}")
finally:
    PAGE.write_text(src)
r = subprocess.run(["uv", "run", "pytest", "-q", "tests/test_strip_click.py"], cwd="abx", capture_output=True, text=True)
print(f"unmutated: exit={r.returncode} {r.stdout.strip().splitlines()[-1]}")
