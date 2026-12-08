"""#283 r2 verifier: main vs branch from edge/{main,branch}/edge.txt RESULTS rows (r1 verifier's edge.py).
right = the field's value afterwards is what the text means (EXPECT); runs counted per case."""
import ast, sys
from collections import defaultdict
from pathlib import Path
EXPECT = {("Stretch date", 0): "2029-02-16", ("Nomonth date", 0): "2029-01-16", ("Season", 0): "2028-03",
          ("Local when", 0): "2029-02-16T10:30", ("Week no", 0): "2028-W05", ("Rtl date", 0): "2029-02-16",
          ("Narrow date", 0): "2029-02-16", ("Tee date", 0): "2029-02-16", ("Tee date", 1): "2029-02-16",
          ("Tee time", 0): "22:30", ("Probe date", 0): "2029-02-16", ("Probe time", 0): "22:30",
          ("Hidmonth date", 0): "2029-01-16", ("Noedit date", 0): "2029-02-16", ("Nohour time", 0): "22:30"}
LABEL = {("Tee date", 0): "Tee date, same-origin iframe", ("Tee date", 1): "Tee date, cross-site iframe (OOPIF)"}
here = Path(sys.argv[1])
side = {}
for s in ("main", "branch"):
    text = (here / "edge" / s / "edge.txt").read_text().split("RESULTS\n", 1)[1]
    d = defaultdict(list)
    for l in text.splitlines():
        if l.startswith("("):
            name, i, typed, code, line, value = ast.literal_eval(l)
            d[(name, i)].append((code, line[0] if line else "", value))
    side[s] = d
print(f"{'case':38} {'main right':>10} {'branch right':>12}  main outputs || branch outputs")
worse = []
for k, want in EXPECT.items():
    if not side["branch"].get(k):
        continue
    m = sum(v == want for _, _, v in side["main"][k])
    b = sum(v == want for _, _, v in side["branch"][k])
    mo = sorted({f"{line} -> {v}" for _, line, v in side["main"][k]})
    bo = sorted({f"{line} -> {v}" for _, line, v in side["branch"][k]})
    print(f"{LABEL.get(k, k[0]):38} {m:>7}/{len(side['main'][k])} {b:>9}/{len(side['branch'][k])}  {'; '.join(mo)} || {'; '.join(bo)}")
    if m > b:
        worse.append(k)
print("cases where main sets the right value more often than the branch:", worse or "none")
