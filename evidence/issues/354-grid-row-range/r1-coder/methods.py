import re, sys
from pathlib import Path
sys.path.insert(0, sys.argv[2])
from test_allowlist import TOKEN
used = sorted({f"{m.group(1)}.{m.group(2)}" for f in Path(sys.argv[1]).glob("*.py") for m in TOKEN.finditer(f.read_text())})
print("\n".join(used))
