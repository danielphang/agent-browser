"""Per-button `abx click` wall time on hover.html (follow.html), read from t_abx transcripts: `[exit N] [T s]` after
each `$ abx click` line, in page order (Ada, Ben, Cy, Dee, Eve, Fay), one row per load.

    python3 click_times.py <label>=<transcript.txt> ..."""
import re
import sys

NAMES = ["Ada", "Ben", "Cy", "Dee", "Eve", "Fay"]
for arg in sys.argv[1:]:
    label, path = arg.split("=", 1)
    text = open(path).read()
    clicks = re.findall(r"^\$ abx click \S+\n\[exit (\d)\] \[([\d.]+)s\]", text, re.M)
    print(f"{label}: {path}")
    for i in range(0, len(clicks), 6):
        row = clicks[i:i + 6]
        print("  " + "  ".join(f"{n} {t}s(exit {c})" for n, (c, t) in zip(NAMES, row)))
    later = [float(t) for k, (c, t) in enumerate(clicks) if k % 6]
    print(f"  mean of Ben..Fay over all loads: {sum(later) / len(later):.2f}s ({len(later)} clicks)")
