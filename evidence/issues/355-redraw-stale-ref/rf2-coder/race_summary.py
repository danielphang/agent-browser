"""Count the `ROW race` lines of edges_check.py:race and r2-verifier/race_over.py outputs (#355 rf1; rf2 copy that also reads the over3 field race_over.py adds).

    python3 race_summary.py <file>...

Each load is one of: refused (abx exit 1 with `stale ref`); pressed Product 3; pressed another product with the redraw
before the mousedown (abx pressed the rewritten row and printed ok: the defect); pressed another product with the
redraw after the mousedown (the page rewrote the row while the button was held, after abx's last look); other."""
import re
import sys
from collections import Counter

ROW = re.compile(r"ROW race delay=(\d+) .*?click=(\d) .*? redrawn=(\d+|no)(?: over3=(?:\d+|no))? firstmove=(\d+|no) down=(\d+|no) "
                 r"clicks=filter(?:,([^#]*)#)?")

for path in sys.argv[1:]:
    kinds = Counter()
    for line in open(path):
        if not (m := ROW.search(line)):
            continue
        _, code, redrawn, _, down, product = m.groups()
        if code == "1" and "stale ref" in line:
            kind = "refused"
        elif code == "0" and product == "Product 3":
            kind = "pressed Product 3"
        elif code == "0" and product and down != "no" and redrawn != "no" and int(redrawn) < int(down):
            kind = "pressed another product, redraw before mousedown"
        elif code == "0" and product and down != "no" and redrawn != "no":
            kind = "pressed another product, redraw after mousedown"
        else:
            kind = "other: " + line.strip()[:120]
        kinds[kind] += 1
    print(f"{path}: {sum(kinds.values())} loads")
    for kind, n in sorted(kinds.items()):
        print(f"  {n:3d}  {kind}")
