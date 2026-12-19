#!/usr/bin/env python3
"""#182 coder rf1: do the strip unit tests catch the V2 fix being undone, or done the naive way? Applies each mutant to
abx/abx/page.py in place, runs tests/test_strip_click.py, restores the file (always). Run from the worktree root:

    python3 <this file>"""
import subprocess
from pathlib import Path

PAGE = Path("abx/abx/page.py")
FRAMES = "rects = [[sc[0] + ox, sc[1] + oy, sc[2], sc[3]], [0, 0, vw, vh], *await self.frame_clips()]"
MUTANTS = {
    "M1 strip bounded by the viewport only (r1 code: frames ignored)":
        (FRAMES, "rects = [[sc[0] + ox, sc[1] + oy, sc[2], sc[3]], [0, 0, vw, vh]]"),
    "M2 strip bounded by every rect in clips, the element's own scroll container included (V2's suggested fix)":
        (FRAMES, "rects = [[sc[0] + ox, sc[1] + oy, sc[2], sc[3]], [0, 0, vw, vh], *await self.clips(backend_id)]"),
}
src = PAGE.read_text()
try:
    for name, (old, new) in MUTANTS.items():
        assert src.count(old) == 1, name
        PAGE.write_text(src.replace(old, new))
        r = subprocess.run(["uv", "run", "pytest", "-q", "tests/test_strip_click.py"], cwd="abx", capture_output=True,
                           text=True)
        failed = [ln for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
        print(f"{name}: exit={r.returncode} {'KILLED' if r.returncode else 'SURVIVED'}\n  " + "\n  ".join(failed)
              + f"\n  {r.stdout.strip().splitlines()[-1]}")
finally:
    PAGE.write_text(src)
print("page.py restored:", PAGE.read_text() == src)
