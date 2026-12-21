"""#327 r1 verifier: how many hit-test samples Tab.page_wheel_point makes on footpanel.html (`scroll down 600`, a
1185x713 viewport (diag-viewport.txt), a fixed panel that scrolls over y >= 597.9). The path list is built with the same
expression as abx/abx/page.py page_wheel_point; a path stops at its first sample on the panel (WHEEL_JS answers its
rect), and every sample above the panel passes. 20 random seeds."""
import random
vw, vh, dy, dock = 1185, 713, 600, 597.92  # the repro Chrome's viewport and dock top (diag-viewport.txt)
totals = []
for seed in range(20):
    rng = random.Random(seed)
    first = (vw / 2 + rng.uniform(-0.25, 0.25) * vw, vh / 2 + rng.uniform(-0.25, 0.25) * vh)
    at = (0.5, 0.7, 0.3, 0.9, 0.1)
    grid = [(vw * (fx + rng.uniform(-0.05, 0.05)), vh * (fy + rng.uniform(-0.05, 0.05))) for fy in at for fx in at]
    n = int(abs(dy) // 40) + 1
    paths = [[(x, y + dy * k / n) for k in range(n + 1) if 0 <= y + dy * k / n < vh] for x, y in [first, *grid]]
    samples = sum(next((i + 1 for i, (_, y) in enumerate(p) if y >= dock), len(p)) for p in paths)
    passing = [p for p in paths if all(y < dock for _, y in p)]
    totals.append(samples)
    print(f"seed {seed}: {len(paths)} paths, {samples} samples, paths with no sample on the panel: {len(passing)}")
print(f"samples per scroll: min {min(totals)} max {max(totals)} mean {sum(totals) / len(totals):.0f}")
