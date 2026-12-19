"""#174 rf2 coder: each mutant edits abx/abx/page.py in place, runs the sticky unit tests, and restores the file.
Usage (worktree root): uv run --project abx python evidence/issues/174-sticky-bar-click/rf2-coder/mutants.py"""
import subprocess
from pathlib import Path

PAGE = Path("abx/abx/page.py")
MUTANTS = {
    "M1 no same-cover stop": ("if not cover or cover == held or not", "if not cover or not"),
    "M2 held never recorded": ("                    held = cover\n", "                    pass\n"),
    "M3 the r2 code's stop (box stopped moving)": ("if not cover or cover == held or not",
                                                  "if not cover or (x, y) == last or not",
                                                  "                    held = cover\n",
                                                  "                    last = (x, y)\n"),
}
src = PAGE.read_text()
try:
    for name, edits in MUTANTS.items():
        out = src
        for old, new in zip(edits[::2], edits[1::2]):
            assert out.count(old) == 1, name
            out = out.replace(old, new)
        PAGE.write_text(out)
        r = subprocess.run(["uv", "run", "pytest", "-q", "tests/test_sticky_click.py"], cwd="abx", capture_output=True,
                           text=True)
        failed = [ln.split("::")[1].split(" ")[0] for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
        print(f"{name}: exit={r.returncode} {r.stdout.strip().splitlines()[-1]}\n  failed: {failed}")
finally:
    PAGE.write_text(src)
