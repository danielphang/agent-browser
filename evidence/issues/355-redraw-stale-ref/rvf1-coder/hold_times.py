"""#355 rvf1: the mousedown-to-mouseup hold of every click probe.js logged in a t_abx.py run (probe.jsonl), one per
(page load, click time). abx draws each hold from 40 to 140 ms (human.hold_ms); this prints how the logged holds fall.

    python3 hold_times.py <label> <run dir>/probe.jsonl [...]"""
import json
import statistics
import sys

for label, path in zip(sys.argv[1::2], sys.argv[2::2]):
    clicks = {}
    for line in open(path):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        for c in (d.get("x") or {}).get("clicks") or []:
            if c.get("hold") is not None:
                clicks[(d.get("pid"), c.get("t"))] = c["hold"]
    h = sorted(clicks.values())
    print(f"{label}: clicks={len(h)} min={h[0]} median={statistics.median(h)} mean={statistics.mean(h):.1f} "
          f"max={h[-1]} over_140ms={sum(x > 140 for x in h)} over_150ms={sum(x > 150 for x in h)}")
