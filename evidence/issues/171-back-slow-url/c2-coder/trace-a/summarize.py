"""Per `abx back` run in a <tree>.cdp.jsonl trace: each CDP call that took over 50 ms, and when the command ended.
Times are seconds from the command's first call. Usage: python3 summarize.py main.cdp.jsonl ..."""
import json
import sys

for path in sys.argv[1:]:
    rows = [json.loads(line) for line in open(path)]
    runs = [[rows[0]]]
    for r in rows[1:]:
        (runs.append([r]) if r["t0"] - runs[-1][-1]["t0"] > 5 else runs[-1].append(r))
    print(f"== {path}")
    for run in runs:
        t0 = run[0]["t0"]
        held = [r for r in run if r["dt"] > 0.05]
        for r in held:
            print(f"  call at {r['t0'] - t0:5.2f} s held {r['dt']:4.2f} s: {r['m']} {r['expr']}")
        end = run[-1]["t0"] + run[-1]["dt"] - t0
        commit = held[0]["t0"] + held[0]["dt"] - t0 if held else float("nan")
        print(f"  first held call answered at {commit:.2f} s; back's last call ends at {end:.2f} s "
              f"({end - commit:.2f} s after)")
