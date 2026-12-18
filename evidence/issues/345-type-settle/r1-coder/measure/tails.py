"""#345: the time from the last key the page saw to the end of `abx type`, per version and field, from a measure.py run.

python3 evidence/issues/345-type-settle/r1-coder/measure/tails.py <run folder with rows.jsonl and probe.jsonl.gz>

A whole `type` also holds the pointer's path and the human key timing, both random, so its median moves by a few
hundred ms between runs. The tail after the last key leaves those out: on main it is the act's own checks and the
process exit, and the settle adds to it.
"""
import gzip
import json
import statistics
import sys
from pathlib import Path

run = Path(sys.argv[1])
rows = [json.loads(ln) for ln in (run / "rows.jsonl").read_text().splitlines()]
probe = [json.loads(ln) for ln in gzip.open(run / "probe.jsonl.gz", "rt") if ln.strip()]


def tail(row):
    tag = f"{row['version']}-{row['field']}-{row['run']}"
    t0, t1 = row["type"]["t0"] * 1000, row["type"]["t1"] * 1000
    x = max((p for p in probe if p.get("tag") == tag), key=lambda p: p["wall"])["x"]
    last = max(k["wall"] for k in x["keys"] if t0 - 300 <= k["wall"] <= t1 + 300)
    return (t1 - last) / 1000


out = [f"#345 tail = end of `abx type` - the last key event the page logged; {run}"]
for field in ("combobox", "plain"):
    med = {}
    for version in ("main", "branch"):
        tails = sorted(round(tail(r), 3) for r in rows if r["version"] == version and r["field"] == field)
        med[version] = statistics.median(tails)
        out.append(f"{field:8} {version:6} median {med[version]:.3f}s min {tails[0]:.3f}s max {tails[-1]:.3f}s {tails}")
    out.append(f"{field:8} median difference (branch - main): {med['branch'] - med['main']:+.3f}s")
print("\n".join(out))
