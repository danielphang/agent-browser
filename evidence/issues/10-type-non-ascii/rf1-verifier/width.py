# Character (not byte) widths of SKILL.md lines; the edited abx type entry is lines 113-118.
import sys
lines = open(sys.argv[1], encoding="utf-8").read().splitlines()
over = [(i, len(l)) for i, l in enumerate(lines, 1) if len(l) > 120]
print("lines over 120 chars:", over)
for i in range(113, 119): print(i, len(lines[i-1]), lines[i-1])
