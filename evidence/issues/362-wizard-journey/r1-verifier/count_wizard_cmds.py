"""Count check_wizard's abx commands and their time in a t_abx.py transcript: python3 count_wizard_cmds.py <transcript>"""
import re
import sys

t = open(sys.argv[1]).read()
cmds = re.findall(r'^\$ abx (.*)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]', t, re.M)
first = next(i for i, c in enumerate(cmds) if 'wizard.html?tag=wiz0' in c[0])
last = next(i for i, c in enumerate(cmds) if 'wizard.html?tag=wiztaken' in c[0]) + 5
sel = cmds[first:last + 1]
print("first:", sel[0][0], "| last:", sel[-1][0], "| next:", cmds[last + 1][0])
print("commands:", len(sel))
print("sum of command secs:", round(sum(float(c[2]) for c in sel), 1))
print("wall secs (first t0 to last t0 + its secs):", round(float(sel[-1][3]) + float(sel[-1][2]) - float(sel[0][3]), 1))
