"""Apply each mutant of the V1 fix to the checkout, run test_pace.py + test_status.py, restore with git checkout.
A mutant is killed when pytest exits non-zero. Usage (repo root, clean tree): python3 -I <this file>"""
import subprocess, sys
from pathlib import Path
MUTANTS = [
    ("M1 no open clause in Pacer.response", "abx/abx/pace.py",
     '                if kind == "open":\n                    streak.pop(domain, None)\n', ""),
    ("M2 act does not pass its kind to check_status", "abx/abx/cli.py",
     "await self.check_status(doc, kind)", "await self.check_status(doc)"),
    ("M3 check_status always says open", "abx/abx/cli.py",
     "self.pacer.response(self.domain, status, domain, kind)", 'self.pacer.response(self.domain, status, domain, "open")'),
    ("M4 every act counts as open (main's rule)", "abx/abx/pace.py", 'if kind == "open":', "if True:"),
]
for name, path, old, new in MUTANTS:
    f = Path(path)
    src = f.read_text()
    assert src.count(old) == 1, name
    f.write_text(src.replace(old, new))
    try:
        r = subprocess.run(["uv", "run", "pytest", "-q", "tests/test_pace.py", "tests/test_status.py"], cwd="abx",
                           capture_output=True, text=True)
    finally:
        subprocess.run(["git", "checkout", "--", path], check=True)
    failed = [l for l in r.stdout.splitlines() if l.startswith("FAILED")]
    print(f"{name}: pytest exit {r.returncode} -> {'KILLED' if r.returncode else 'SURVIVED'}")
    for l in failed:
        print(f"    {l}")
print("tree clean after restore:", subprocess.run(["git", "status", "--porcelain", "abx"], capture_output=True, text=True).stdout == "")
