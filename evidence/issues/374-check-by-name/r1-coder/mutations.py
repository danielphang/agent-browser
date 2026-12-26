"""#374: break the behaviour test_it_check_names.py guards, on a copy of t_abx.py, and run the test on each copy.

Usage: python mutations.py <t_abx.py> <test_it_check_names.py> <abx project dir>
  M1: one call reads its name by position again: check("back", ...) -> check(ALL_CHECKS[26], ...)
  M2: a copied call keeps another check's name: the `type --clear` check's call passes the `press Enter` name
  M3: a name in ALL_CHECKS whose call spells it differently (a rename made in one place only)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

harness, test, project = (Path(p).resolve() for p in sys.argv[1:4])
src = harness.read_text(encoding="utf-8")
clear, enter = '"type --clear empties the field"', '"press Enter fields"'
mutants = {
    "none (the branch as committed)": src,
    "M1 positional read": src.replace('check("back", ', "check(ALL_CHECKS[26], ", 1),
    "M2 copied call keeps another name": src.replace(f"check({clear},", f"check({enter},", 1),
    "M3 renamed in ALL_CHECKS only": src.replace(f"{clear}, {enter},", f'"type --clear empties a field", {enter},', 1),
}
for label, text in mutants.items():
    assert label.startswith("none") or text != src, label
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "stealth-check").mkdir()
        (Path(d) / "abx" / "tests").mkdir(parents=True)
        (Path(d) / "stealth-check" / "t_abx.py").write_text(text, encoding="utf-8")
        (Path(d) / "abx" / "tests" / test.name).write_text(test.read_text())
        r = subprocess.run(["uv", "run", "--project", str(project), "pytest", "-q", "-p", "no:cacheprovider",
                            "abx/tests"], cwd=d, capture_output=True, text=True)
    print(f"{label}: pytest exit {r.returncode}")
    for ln in r.stdout.splitlines():
        if ln.startswith(("FAILED", "E  ")) or " passed" in ln or " failed" in ln:
            print("  " + ln[:200])
