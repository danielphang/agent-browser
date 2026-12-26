"""Compare two vregress.py runs command by command. Page-logged Date.now() values (13 digits) and `secs` are
normalized, and so are snapshot refs and the screenshot path; everything else (exit, stdout, stderr) must match or the row prints both sides in full.
Then the action-log rows, with their time fields dropped, refs masked and main's rows of removed commands set aside. Usage: vcompare.py <main.jsonl> <branch.jsonl>"""
import difflib
import json
import re
import sys

TIME_KEYS = {"ts", "duration_s", "waited_s"}
REMOVED = {"forward", "tabs"}  # with a wait whose args hold url or value: what the branch refuses before a run


def load(path):
    lines = [json.loads(l) for l in open(path)]
    return lines[:-1], lines[-1]["actions"]


def norm(s):
    """Page-logged times and snapshot refs (backend node ids, which differ between two Chrome processes) are masked."""
    s = re.sub(r"vreg-(main|branch)/home/runs/[\d-]+/\d{6}-", "vreg-<build>/home/runs/<date>/<time>-", s)
    return re.sub(r"\b(f\d+)?e\d+\b", "eN", re.sub(r"\b\d{13}\b", "<T>", s))


def strip(row):
    return norm(json.dumps({k: v for k, v in row.items() if k not in TIME_KEYS}, ensure_ascii=False))


def removed(row):
    return row["command"] in REMOVED or row["command"] == "wait" and ({"url", "value"} & set(row["args"]))


(main, ma), (branch, ba) = load(sys.argv[1]), load(sys.argv[2])
assert [r["step"] for r in main] == [r["step"] for r in branch], "the two runs ran different steps"
same = diff = 0
slower = []
for m, b in zip(main, branch):
    same_argv = norm(" ".join(m["argv"])) == norm(" ".join(b["argv"]))
    argv = " ".join(m["argv"]) if m["argv"] == b["argv"] else f"{' '.join(m['argv'])} | {' '.join(b['argv'])}"
    eq = same_argv and m["exit"] == b["exit"] and norm(m["stdout"]) == norm(b["stdout"]) \
        and norm(m["stderr"]) == norm(b["stderr"])
    slower.append((round(b["secs"] - m["secs"], 2), m["step"], argv))
    print(f"{'same' if eq else 'DIFF':5} {m['step']:11} abx {argv}  exit main={m['exit']} branch={b['exit']}  "
          f"secs main={m['secs']} branch={b['secs']}")
    if eq:
        same += 1
        continue
    diff += 1
    for stream in ("stdout", "stderr"):
        if norm(m[stream]) != norm(b[stream]):
            print(f"   {stream}, normalized, main (-) against the branch (+):")
            for l in difflib.unified_diff(norm(m[stream]).splitlines(), norm(b[stream]).splitlines(), lineterm="", n=1):
                if not l.startswith(("---", "+++")):
                    print("      " + l)
gone = [r for r in ma if removed(r)]
kept = [r for r in ma if not removed(r)]
print(f"\nactions: main {len(ma)} rows ({len(gone)} of removed commands: "
      f"{[(r['command'], sorted(r['args'])) for r in gone]}), branch {len(ba)} rows")
same_rows = 0
for i, (m, b) in enumerate(zip(kept, ba)):
    if strip(m) == strip(b):
        same_rows += 1
    else:
        print(f"  action row {i} differs:\n    main   {strip(m)}\n    branch {strip(b)}")
print(f"action rows: {same_rows} of {len(ba)} the same once times and refs are masked; main's rows left unpaired: "
      f"{len(kept) - len(ba)}")
slower.sort(reverse=True)
print(f"\nSUMMARY: {len(main)} commands; same {same}, differ {diff}; branch slower than main by at most "
      f"{slower[0][0]} s ({slower[0][1]}: abx {slower[0][2]})")
