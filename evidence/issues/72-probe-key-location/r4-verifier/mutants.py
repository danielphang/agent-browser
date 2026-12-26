# usage: mutants.py <worktree>: runs test_it_c13_name's test against mutated copies of t_abx.py (scratch), prints each outcome
import importlib.util, sys, tempfile
from pathlib import Path
wt = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("t", wt / "abx/tests/test_it_c13_name.py")
t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
src = (wt / "stealth-check/t_abx.py").read_text()
call = 'check("probe: left Shift/Meta/Control/Alt report location 1, every other key 0 (C13)",'
name_line = '    "probe: left Shift/Meta/Control/Alt report location 1, every other key 0 (C13)",\n'
assert src.count(call) == 1 and src.count(name_line) == 1
mutants = {
    "HEAD unchanged": src,
    "by index [306] (C13's index now)": src.replace(call, "check(ALL_CHECKS[306],"),
    "by index [222] (what git would have kept; now main's first drag check)": src.replace(call, "check(ALL_CHECKS[222],"),
    "C13 call duplicated": src.replace(call, call.replace("check(", "check(") , 1).replace(
        "    # 13b upload (#8, #161)", "    " + call + " True)\n    # 13b upload (#8, #161)", 1),
    "C13 name dropped from ALL_CHECKS": src.replace(name_line, ""),
}
d = Path(tempfile.mkdtemp())
for label, text in mutants.items():
    p = d / "t_abx.py"; p.write_text(text); t.HARNESS = p
    try:
        t.test_c13_is_reported_by_one_check_call_that_passes_its_name_as_text(); out = "PASS"
    except AssertionError as e:
        out = f"FAIL (AssertionError {e})"
    except Exception as e:
        out = f"FAIL ({type(e).__name__}: {e})"
    print(f"{label}: {out}")
