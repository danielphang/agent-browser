"""#307 r2 verifier: tally checks 112-114 (#164 V1, #164 RV1) (the #209 stray-keyup checks) over every proxied run in this folder,
branch vs main, and a one-sided Fisher exact test (branch fails more often) on runs and on checks.
Usage: python3 flake_tally.py (from this folder)."""
import glob
import re
from math import comb

# ALL_CHECKS[112], [113] (both tagged #164 V1) and [114] (#164 RV1), by the start of their names
NAMES = {"112 icon (V1)": "type: an icon that focuses", "113 focusable icon (V1)": "type: a focusable icon that focuses",
         "114 combobox (RV1)": "type: a <button role=combobox>"}


def rows(path):
    out = {}
    for line in open(path, errors="replace"):
        m = re.match(r"(PASS|FAIL) (.*)", line)
        if m:
            for tag, start in NAMES.items():
                if m.group(2).startswith(start):
                    out[tag] = (m.group(1), re.search(r"keys=\[(\('u', 'e', '\w+'\))?", line).group(1) or "")
    return out


def fisher_greater(a, b, c, d):
    """P(X >= a) for the top-left cell of [[a, b], [c, d]] with fixed margins (one-sided)."""
    n, r1, c1 = a + b + c + d, a + b, a + c
    return sum(comb(c1, x) * comb(n - c1, r1 - x) for x in range(a, min(r1, c1) + 1)) / comb(n, r1)


sets = {"branch": sorted(glob.glob("it-branch-proxied*.txt")) + sorted(glob.glob("ab-[1-9]-branch.txt")) + ["ab-0-branch-sigint-ignored.txt"],
        "main": [f for f in sorted(glob.glob("it-main-proxied*.txt")) if "attempt0" not in f and "proxy-log" not in f] + sorted(glob.glob("ab-[1-9]-main.txt"))}
sets["branch"] = [f for f in sets["branch"] if "proxy-log" not in f]
tot = {}
for side, files in sets.items():
    runs = fail_runs = checks = fail_checks = 0
    print(f"== {side}")
    for f in files:
        r = rows(f)
        if not r:
            print(f"  {f}: no V1/RV1 row"); continue
        runs += 1; checks += len(r)
        fails = [t for t, (s, _) in r.items() if s == "FAIL"]
        fail_checks += len(fails); fail_runs += bool(fails)
        print(f"  {f}: " + ", ".join(f"{t} {s}{' stray ' + k if s == 'FAIL' else ''}" for t, (s, k) in r.items()))
    tot[side] = (runs, fail_runs, checks, fail_checks)
    print(f"  runs with a FAIL: {fail_runs}/{runs}; failing checks: {fail_checks}/{checks}")
(br, bfr, bc, bfc), (mr, mfr, mc, mfc) = tot["branch"], tot["main"]
print(f"\none-sided Fisher, branch fails more often than main:")
print(f"  runs:   p = {fisher_greater(bfr, br - bfr, mfr, mr - mfr):.3f}  ({bfr}/{br} vs {mfr}/{mr})")
print(f"  checks: p = {fisher_greater(bfc, bc - bfc, mfc, mc - mfc):.3f}  ({bfc}/{bc} vs {mfc}/{mc})")
