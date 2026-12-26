"""Which code points does key_for_char accept on main vs on this branch? Run from abx/: uv run python <this file>."""
import collections
import sys
import unicodedata

from abx import human


def main_accepts(ch):
    return ch.isprintable() or unicodedata.category(ch) == "Zs"


def branch_accepts(ch):
    try:
        human.key_for_char(ch)
        return True
    except ValueError:
        return False


print(f"CPython {sys.version.split()[0]}, unicodedata {unicodedata.unidata_version}")
changed = collections.Counter()
for cp in range(sys.maxunicode + 1):
    ch = chr(cp)
    m, b = main_accepts(ch), branch_accepts(ch)
    if m != b:
        changed[(unicodedata.category(ch), "main refuses, branch accepts" if b else "main accepts, branch refuses")] += 1
print(f"code points checked: {sys.maxunicode + 1}")
for (cat, how), n in sorted(changed.items()):
    print(f"  category {cat}: {n} code points, {how}")
print("only Cn changed, and only toward accept:", set(changed) == {("Cn", "main refuses, branch accepts")})
