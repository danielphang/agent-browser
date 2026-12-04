"""Proof for #77: the D1 row in TELLS.md names pytest node ids that exist, and its status matches Done-when."""
import re, subprocess, sys
root = sys.argv[1]
row = next(l for l in open(f"{root}/TELLS.md") if l.startswith("| D1 |"))
cols = [c.strip() for c in row.strip().strip("|").split("|")]
test_col, status = cols[3], cols[4]
print("D1 test column :", test_col); print("D1 status      :", status)
names = [n for n in re.findall(r"test_\w+", test_col) if n != "test_pace"]  # skip the module name
print("named tests    :", names)
ok = status == "TESTED (unit: gap CV/medians); per-window caps TODO (#12)"
print("status matches Done-when:", ok)
if not names:
    print("RESULT: FAIL (no test named)"); sys.exit(1)
ids = [f"tests/test_pace.py::{n}" for n in dict.fromkeys(names)]
r = subprocess.run(["uv", "run", "pytest", "-v", *ids], cwd=f"{root}/abx", capture_output=True, text=True)
print(r.stdout[-1500:], r.stderr[-500:]); print("pytest exit:", r.returncode)
res = ok and r.returncode == 0
print("RESULT:", "PASS" if res else "FAIL"); sys.exit(0 if res else 1)
