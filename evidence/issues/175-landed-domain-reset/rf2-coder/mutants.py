"""Apply each mutant of the V2 fix, run test_pace.py + test_status.py, then write the original file back. A mutant is
killed when pytest exits non-zero. M2 (the r2 verifier's suggestion: no `open` clause) also runs flows.py, to show
what the tests guard against. Usage (repo root, clean tree): python3 -I <this file>"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULE = 'if kind == "open" or start_status not in (0, *BACKOFF_STATUS):'
MUTANTS = [
    ("M1 rf1's rule: only an open ends the paced domain's streak", "abx/abx/pace.py", RULE, 'if kind == "open":'),
    ("M2 no open clause (start status alone)", "abx/abx/pace.py", RULE,
     "if start_status not in (0, *BACKOFF_STATUS):"),
    ("M3 a page with no status (0) counts as a normal answer", "abx/abx/pace.py", RULE,
     'if kind == "open" or start_status not in BACKOFF_STATUS:'),
    ("M4 a 429/503 start page counts as a normal answer", "abx/abx/pace.py", RULE,
     'if kind == "open" or start_status != 0:'),
    ("M5 main's rule: every normal status ends the paced domain's streak", "abx/abx/pace.py", RULE, "if True:"),
    ("M6 Run.act does not pass the start status", "abx/abx/cli.py",
     "await self.check_status(doc, kind, start_status)", "await self.check_status(doc, kind)"),
    ("M7 check_status does not pass the start status", "abx/abx/cli.py",
     "self.pacer.response(self.domain, status, domain, kind, start_status)",
     "self.pacer.response(self.domain, status, domain, kind)"),
]
for name, path, old, new in MUTANTS:
    f = Path(path)
    src = f.read_text()
    assert src.count(old) == 1, name
    f.write_text(src.replace(old, new))
    try:
        r = subprocess.run(["uv", "run", "pytest", "-q", "tests/test_pace.py", "tests/test_status.py"], cwd="abx",
                           capture_output=True, text=True)
        flows = subprocess.run([sys.executable, "-I", str(HERE / "flows.py"), str(Path("abx").resolve())],
                               capture_output=True, text=True).stdout if name.startswith("M2") else ""
    finally:
        f.write_text(src)
    print(f"{name}: pytest exit {r.returncode} -> {'KILLED' if r.returncode else 'SURVIVED'}")
    for line in r.stdout.splitlines():
        if line.startswith("FAILED"):
            print(f"    {line}")
    for line in flows.splitlines()[1:]:
        print(f"    flows.py under this mutant: {line}")
print("tree clean after restore:",
      subprocess.run(["git", "status", "--porcelain", "abx"], capture_output=True, text=True).stdout == "")
