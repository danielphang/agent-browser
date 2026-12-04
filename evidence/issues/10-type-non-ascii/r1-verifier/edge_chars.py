"""key_for_char on edge characters a verifier would try (#10). Run: cd abx && uv run python ../<this file>."""
from abx import human
for ch in ["é", "É", "İ", "ı", "ǅ", "Å", "ﬁ", "Ａ", "ẞ", "́", "️", "　", " ", " ", "­", "‍", "😀"]:
    try:
        k = human.key_for_char(ch)
        print(f"U+{ord(ch):04X} {ch!r}: code={k['code']!r} kc={k['windowsVirtualKeyCode']} shift={k['shift']}")
    except ValueError as e:
        print(f"U+{ord(ch):04X} {ch!r}: ValueError {e}")
