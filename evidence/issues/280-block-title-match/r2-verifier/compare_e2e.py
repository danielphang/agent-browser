"""Per-page table from two e2e_probe.py outputs: open exit, snapshot exit and mult on each side, and whether they match.
Usage: compare_e2e.py <main e2e output> <branch e2e output>"""
import re
import sys


def rows(path):
    out, name = {}, None
    for line in open(path, encoding="utf-8"):
        if re.fullmatch(r"[a-z0-9]+\n", line):
            name = line.strip()
            out[name] = {}
        elif name and (m := re.match(r"\s+(open|snapshot) exit=(\d+)", line)):
            out[name][m[1]] = int(m[2])
        elif name and (m := re.match(r"\s+mult=([\d.]+)", line)):
            out[name]["mult"] = float(m[1])
    return out


main, branch = rows(sys.argv[1]), rows(sys.argv[2])
print(f"{'page':10} {'main open/snap/mult':22} {'branch open/snap/mult':22} same")
for name in main:
    a, b = main[name], branch.get(name, {})
    fmt = lambda r: f"{r.get('open')}/{r.get('snapshot')}/{r.get('mult')}"
    print(f"{name:10} {fmt(a):22} {fmt(b):22} {'yes' if a == b else 'NO'}")
