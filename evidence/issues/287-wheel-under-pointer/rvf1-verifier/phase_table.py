"""Verifier rvf1 #287: summarise busyphase.txt per side. usage: python3 -I phase_table.py busyphase.txt"""
import re, statistics, sys
ph = {"main": [], "fix": []}
for ln in open(sys.argv[1]):
    m = re.match(r"(main|fix) run \d+: .* ph=([\d,-]+)", ln)
    if m:
        ph[m[1]] += [int(x) for x in m[2].split(",") if x != "-1"]
print("side  n   min  median  max  le8  in_busy(50-450)  over135  (a wheel on its own clock: over135 ~ 315/450 = 70%)")
for k, v in ph.items():
    print(f"{k:5} {len(v):3} {min(v):4} {statistics.median(v):7} {max(v):4} {sum(x <= 8 for x in v):4} "
          f"{sum(50 <= x < 450 for x in v):6} {sum(x > 135 for x in v):12}")
