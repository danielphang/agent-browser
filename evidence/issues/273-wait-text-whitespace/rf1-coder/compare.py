"""Join the RESULTS lines of repro-main.txt, repro-before.txt and repro-fix.txt (same script, pages and strings) into
one table of exit codes. usage: python3 compare.py (from this folder)"""
import collections
import json
from pathlib import Path

here = Path(__file__).parent
runs = {label: [json.loads(line) for line in (here / f"repro-{label}.txt").read_text().splitlines()
                if line.startswith('{"page"')] for label in ("main", "before", "fix")}
assert len({len(r) for r in runs.values()}) == 1
counts = collections.Counter({"FIX WORSE THAN MAIN": 0, "fix worse than before": 0})
print("# main ce6ca774 vs branch before this wave (8bb95493, code = b01f96ad) vs fix wave (319efa6a): exit codes")
for m, b, f in zip(runs["main"], runs["before"], runs["fix"]):
    assert (m["page"], m["src"], m["text"]) == (b["page"], b["src"], b["text"]) == (f["page"], f["src"], f["text"])
    verdict = ("FIX WORSE THAN MAIN" if f["exit"] > m["exit"] else "fix better than main" if f["exit"] < m["exit"]
               else "same as main")
    counts[verdict] += 1
    counts["fix worse than before"] += f["exit"] > b["exit"]
    print(f"{m['page']:12} {m['src']:17} {m['text']!r:30} main={m['exit']} before={b['exit']} fix={f['exit']} "
          f"({f['secs']}s)  {verdict}")
print("counts:", dict(counts))
