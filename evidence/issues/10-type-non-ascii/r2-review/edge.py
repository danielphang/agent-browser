import unicodedata
from abx import human
for ch in ["ǅ", "ǈ", "ǋ", "ﬁ", "Ａ", "ı", "İ", "ŉ"]:
    try: k = human.key_for_char(ch); print(repr(ch), unicodedata.category(ch), k["code"], k["windowsVirtualKeyCode"], "shift", k["shift"])
    except ValueError as e: print(repr(ch), "ValueError", e)
