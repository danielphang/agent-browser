#!/usr/bin/env python3
"""#183 mutants: break one rule of the fix at a time, run the #183 tests, restore. Each mutant must fail >= 1 test.
Run from the worktree root: python3 evidence/issues/183-mouse-path-viewport/r1-coder/mutants.py"""
import subprocess
from pathlib import Path

ROOT = Path.cwd()
HUMAN, PAGE = ROOT / "abx/abx/human.py", ROOT / "abx/abx/page.py"
TESTS = ["tests/test_human.py", "tests/test_move.py"]
MUTANTS = [
    ("no zero-length rule", HUMAN, "    if not dist:\n        return [(x3, y3, 0.0)]\n", ""),
    ("move_to passes no viewport", PAGE, "self.rng, size)[1:]", "self.rng)[1:]"),
    ("bow always dropped (k = 0 whenever a viewport is given)", HUMAN,
     "o1, o2 = s * room[s] * o1, s * room[s] * o2", "o1, o2 = 0 * o1, 0 * o2"),
    ("flip only, never flatten", HUMAN, "o1, o2 = s * room[s] * o1, s * room[s] * o2", "o1, o2 = s * o1, s * o2"),
    ("flatten only, never flip", HUMAN, "for s in (1, -1)}", "for s in (1,)}"),
    ("bound only the first control point", HUMAN, "for q, o in zip(chord, (o1, o2))", "for q, o in zip(chord[:1], (o1,))"),
    ("bound x only", HUMAN, "for c, d, size in zip(point, offset, viewport):", "for c, d, size in zip(point[:1], offset, viewport):"),
]


def run():
    p = subprocess.run(["uv", "run", "pytest", "-q", *TESTS], cwd=ROOT / "abx", capture_output=True, text=True)
    return p.returncode, [ln for ln in p.stdout.splitlines() if ln.startswith("FAILED")], p.stdout.strip().splitlines()[-1]


rc, failed, last = run()
print(f"unmutated: exit {rc} {last}")
for name, path, old, new in MUTANTS:
    src = path.read_text()
    assert src.count(old) == 1, name
    path.write_text(src.replace(old, new))
    try:
        rc, failed, last = run()
    finally:
        path.write_text(src)
    print(f"\n{'CAUGHT' if rc else 'MISSED'}: {name}\n  {last}" + "".join(f"\n  {f}" for f in failed))
