import subprocess, sys
from pathlib import Path
P = Path("abx/page.py")
orig = P.read_text()
M = {
 "M1 frame around this one not judged there (main's at-once refusal)":
   ("reason, cover = await f.parent.hit_cover(f.owner, x, y, around=True) if f.parent else (\"\", None)", "reason, cover = \"\", None"),
 "M2 pointer kept where it rests when inside the area (no move onto the middle row)":
   ("            await self.move_to(*(at if around else human.click_point((area[0], mid, area[2], 0), self.rng)), area[2])\n",
    "            if not (area[0] <= mx < area[0] + area[2] and area[1] <= my < area[1] + area[3]):\n                await self.move_to(*human.click_point(area, self.rng), area[2])\n"),
 "M3 quarter band back instead of the landing hit test":
   ("            if await frame.hit_at(px, mid) == hit:", "            if abs(py - mid) < 0.25 * area[3]:"),
 "M4 no landing hit test (always wheel)":
   ("            if await frame.hit_at(px, mid) == hit:", "            if False:"),
 "M5 a cover in a frame around the element's wheeled from the middle row too (over the frame, chaining)":
   ("(at if around else human.click_point((area[0], mid, area[2], 0), self.rng)), area[2])",
    "human.click_point((area[0], mid, area[2], 0), self.rng), area[2])"),
}
for name, (a, b) in M.items():
    assert orig.count(a) == 1, name
    P.write_text(orig.replace(a, b))
    r = subprocess.run(["uv", "run", "pytest", "-q", "tests/test_sticky_click.py", "tests/test_frames.py", "tests/test_cover.py"], capture_output=True, text=True)
    failed = [l.split("::")[1].split(" ")[0] for l in r.stdout.splitlines() if l.startswith("FAILED")]
    print(f"{name}: exit={r.returncode} {r.stdout.strip().splitlines()[-1]}")
    for f in failed:
        print("   FAILED", f)
P.write_text(orig)
