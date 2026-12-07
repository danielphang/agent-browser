"""Compare per-run focus statuses of two replay_unlocked.py outputs (before / after the R168-1 fix), and list each
run's 'with a front pid' count against its sample count (after), so a pid-less real sample would show."""
import re, sys
def runs(path):
    out, cur = {}, None
    for line in open(path):
        if line.startswith("== "):
            cur = line[3:].strip(); out[cur] = {"st": [], "detail": []}
        elif cur and re.match(r"\s+(PASS|FAIL|INFO|NOT-EXERCISED) focus:", line):
            out[cur]["st"].append(line.split()[0]); out[cur]["detail"].append(line.strip())
    return out
a, b = runs(sys.argv[1]), runs(sys.argv[2])
same = 0
for k in a:
    eq = a[k]["st"] == b[k]["st"]; same += eq
    m = next((re.search(r"samples=(\d+) with a front pid=(\d+)", d) for d in b[k]["detail"] if "with a front pid" in d), None)
    print(("SAME" if eq else "DIFF"), k, "before=", a[k]["st"], "after=", b[k]["st"],
          "| after samples/with pid:", m.groups() if m else None)
print(f"{same}/{len(a)} runs give identical statuses; runs in after: {len(b)}")
