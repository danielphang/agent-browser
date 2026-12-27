"""Resolve the origin/main merge: each conflict keeps main's lines, then the branch's; check_shop's four
ALL_CHECKS indices move past main's three new entries (258 to 261 become 261 to 264)."""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
block = re.compile(r"<<<<<<< HEAD\n(.*?)=======\n(.*?)>>>>>>> origin/main\n", re.S)
for name in ("DECISIONS.md", "stealth-check/t_abx.py"):
    p = root / name
    text, n = block.subn(lambda m: m[2] + ("\n" if name.endswith(".md") else "") + m[1], p.read_text())
    assert n == 1, (name, n)
    p.write_text(text)
    print(f"{name}: {n} conflict kept main's lines, then the branch's")

p = root / "stealth-check/t_abx.py"
text = p.read_text()
start = text.index("\ndef check_shop():")
end = text.index("\ndef ", start + 1)
body = text[start:end]
moved, n = re.subn(r"ALL_CHECKS\[(25[89]|26[01])\]", lambda m: f"ALL_CHECKS[{int(m[1]) + 3}]", body)
assert n == 4, n
p.write_text(text[:start] + moved + text[end:])
print(f"check_shop: {n} indices moved by 3")
