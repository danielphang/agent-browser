"""For each commit, parse ALL_CHECKS in stealth-check/t_abx.py and print what the C13 line's index names."""
import ast, re, subprocess, sys
for rev in sys.argv[1:]:
    src = subprocess.run(["git", "show", f"{rev}:stealth-check/t_abx.py"], capture_output=True, text=True, check=True).stdout
    checks = next(ast.literal_eval(n.value) for n in ast.parse(src).body
                  if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
    c13_line = [l for l in src.splitlines() if re.search(r"check\(ALL_CHECKS\[\d+\], \{k for _, k, _ in seen\}", l)]
    used = int(re.search(r"ALL_CHECKS\[(\d+)\]", c13_line[0]).group(1))
    c13 = [i for i, c in enumerate(checks) if c.endswith("(C13)")]
    print(f"{rev}: len={len(checks)} C13 line uses [{used}] -> {checks[used]!r}; C13 name at {c13}; last entry is C13: {c13 == [len(checks)-1]}")
    for old in (51, 75, 104, 217):
        if old < len(checks) and old != used:
            print(f"    [{old}] here would be {checks[old]!r}")
    uses = [int(m) for m in re.findall(r"ALL_CHECKS\[(\d+)\]", src)]
    print(f"    other check() calls using index {used}: {uses.count(used) - 1}")
