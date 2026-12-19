"""Compare repro-branch.txt and repro-main.txt per abx call: argv, exit, and the result lines (ok/error/new tab/closed
tab/url=/listing), plus the harness's `# claim:` lines. Usage: python3 compare.py repro-branch.txt repro-main.txt"""
import re
import sys


def calls(path):
    out, cur = [], None
    for line in open(path).read().splitlines():
        m = re.match(r"\$ ABX_AGENT=(\S+) abx (.*?)   \[exit (\d+)", line)
        if m:
            cur = [f"{m[1]} abx {m[2]} -> exit {m[3]}"]
            out.append(cur)
        elif line.startswith("# claim"):
            out.append([line])
            cur = None
        elif cur is not None and re.match(r"(ok|error|new tab|closed tab|url=|\s*- http|- about)", line):
            cur.append(line)
        elif cur is not None and line.startswith("#"):
            cur = None
    return out


b, m = calls(sys.argv[1]), calls(sys.argv[2])
diff_other = 0
for i, (x, y) in enumerate(zip(b, m)):
    tabs = " abx tabs " in x[0] + " "
    if x == y:
        print(f"same    #{i:02d} branch: {x}")
    else:
        diff_other += not tabs
        print(f"DIFFERS #{i:02d} branch: {x}\n           main:   {y}")
print(f"\ncalls+claims: branch {len(b)}, main {len(m)}; entries other than `abx tabs` that differ: {diff_other}")
