"""r2 review edge probe: keystroke split + CLI acceptance for cases the earlier rounds did not cover."""
import sys
sys.path.insert(0, "abx")
from abx import human, cli

CASES = {
    "stray ZWJ after a 3-unit keystroke (grinning+VS16+ZWJ+b)": "\U0001F600️‍b",
    "trailing ZWJ after 3-unit keystroke (grinning+VS16+ZWJ)": "\U0001F600️‍",
    "trailing ZWJ after letter (ab+ZWJ) for contrast": "ab‍",
    "e + 2 marks + ZWJ + x": "é̂‍x",
    "capital E + U+0301": "É",
    "keycap 1": "1️⃣",
    "woman+skin+ZWJ+laptop": "\U0001F469\U0001F3FD‍\U0001F4BB",
    "three regional indicators": "\U0001F1EF\U0001F1F5\U0001F1FA",
    "leading combining mark": "́a",
}
for name, t in CASES.items():
    print(f"== {name} {t.encode('unicode_escape').decode()}")
    try:
        ks = human.keystrokes(t)
        print("  keystrokes:", [k.encode('unicode_escape').decode() for k in ks])
        evs = [human.char_key_events(k) for k in ks]
        print("  keys:", [[e['key'].encode('unicode_escape').decode(), e['code'], e['modifiers']] for ev in evs for e in ev if e.get('text')])
    except ValueError as e:
        print("  ValueError:", e)
    try:
        cli.parser().parse_args(["type", "e1", t])
        print("  cli: accepted")
    except SystemExit as e:
        print("  cli: SystemExit", e.code)
