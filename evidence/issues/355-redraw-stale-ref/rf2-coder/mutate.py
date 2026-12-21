"""Copy abx/ to a scratch dir, apply one replacement to abx/page.py, run tests/test_stale_ref.py there."""
import shutil, subprocess, sys
from pathlib import Path
src, dst, old, new = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".venv", "__pycache__"))
p = dst / "abx" / "page.py"
s = p.read_text()
assert s.count(old) == 1, old
p.write_text(s.replace(old, new))
r = subprocess.run(["uv", "run", "pytest", "-q", "tests/test_stale_ref.py"], cwd=dst, capture_output=True, text=True)
print("\n".join(l for l in r.stdout.splitlines() if l.startswith("FAILED") or " passed" in l or " failed" in l))
print(f"exit {r.returncode}")
