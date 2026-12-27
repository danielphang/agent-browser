"""Build sandbox trees: 'real' = HEAD's t_abx.py; 'naive' = #279's name moved back to index 186 (ahead of main's #280 name)."""
import shutil, sys
from pathlib import Path
src, out = Path(sys.argv[1]), Path(sys.argv[2])
name = "    \"type: emoji and symbols newer than Python's Unicode tables land as trusted insertText, keydowns with no key (#279)\",\n"
lines = (src / "stealth-check/t_abx.py").read_text().splitlines(keepends=True)
assert lines.count(name) == 1
anchor = next(i for i, l in enumerate(lines) if l.startswith('    "challenge: a paced [::1] page titled'))
naive = lines[:]; naive.remove(name); naive.insert(anchor, name)
for kind, body in (("real", lines), ("naive", naive)):
    d = out / kind
    (d / "abx/tests").mkdir(parents=True, exist_ok=True); (d / "stealth-check").mkdir(parents=True, exist_ok=True)
    for t in ("test_it_check_ids.py", "test_it_check_sites.py"):
        shutil.copy(src / "abx/tests" / t, d / "abx/tests" / t)
    (d / "stealth-check/t_abx.py").write_text("".join(body))
print("built", out)
