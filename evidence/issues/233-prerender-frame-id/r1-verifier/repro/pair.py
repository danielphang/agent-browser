"""Pair the numbered abx commands of two e2e_v.py outputs: `[n] $ abx ...`, its first two non-ok output lines, and
the exit/time line. Usage: pair.py <main.txt> <branch.txt>"""
import re
import sys


def steps(path):
    out, cur = {}, None
    for line in open(path).read().splitlines():
        if m := re.match(r"\[(\d+)\] \$ abx (.*)", line):
            cur = int(m.group(1))
            out[cur] = {"cmd": m.group(2), "lines": [], "exit": ""}
        elif cur is not None and (m := re.match(r".*\[exit (\d+) after ([\d.]+) s\]", line)):
            out[cur]["exit"] = f"exit {m.group(1)}, {m.group(2)} s"
            cur = None
        elif cur is not None and line.strip() and line != "ok" and len(out[cur]["lines"]) < 2:
            out[cur]["lines"].append(line.strip()[:90])
    return out


a, b = steps(sys.argv[1]), steps(sys.argv[2])
for n in sorted(set(a) | set(b)):
    print(f"{n:2d}. abx {re.sub(r'127.0.0.1:\d+', 'PORT', (b.get(n) or a[n])['cmd'])}")
    for side, s in (("main  ", a.get(n)), ("branch", b.get(n))):
        if s:
            body = re.sub(r"127.0.0.1:\d+", "PORT", " | ".join(s["lines"]) or "(empty)")
            print(f"    {side}: {body}  [{s['exit']}]")
