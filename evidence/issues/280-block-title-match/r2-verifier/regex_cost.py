r"""#280 r2 verifier: does the fix wave's `Access denied(?: \| .* used Cloudflare to restrict access)?` backtrack badly?
Times detect_challenge on long titles that enter the suffix branch and fail at the end. Usage: regex_cost.py <abx dir>"""
import sys
import time

sys.path.insert(0, sys.argv[1])
from abx import page  # noqa: E402

for n in (1_000, 10_000, 100_000, 1_000_000):
    for label, t in (("no-suffix-end", "Access denied | " + "x" * n),
                     ("many ' used '", "Access denied | " + " used Cloudflare" * (n // 16))):
        runs = []
        for _ in range(5):
            t0 = time.perf_counter()
            r = page.detect_challenge(t, [])
            runs.append(time.perf_counter() - t0)
        print(f"len={len(t):>8} {label:14} result={r!r:6} min={min(runs)*1e3:8.3f} ms max={max(runs)*1e3:8.3f} ms (5 runs)")
