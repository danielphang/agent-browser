"""Apply one named mutation to <tree>/abx/abx/page.py; each replaced string must occur exactly once."""
import sys
from pathlib import Path
MUT = {
  "cover-fileok": [("over = fileOk && this.type !== 'file';", "over = false;")],
  "style-fileok": [("const own = fileOk && el.type === 'file' ? el.parentElement || el.getRootNode().host : el;",
                    "const own = el;")],
  "cover-label-own": [("over && e.type === 'file' && (!own || e === own)", "over && e.type === 'file'")],
}
tree, names = Path(sys.argv[1]), sys.argv[2:]
p = tree / "abx/abx/page.py"
s = p.read_text()
for n in names:
    for old, new in MUT[n]:
        assert s.count(old) == 1, (n, old)
        s = s.replace(old, new)
p.write_text(s)
print("applied", names)
