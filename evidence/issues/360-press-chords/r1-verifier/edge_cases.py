"""r1 verifier (#360): pure checks of human.press_key_events, no Chrome.

    uv run --project abx python evidence/issues/360-press-chords/r1-verifier/edge_cases.py <main abx/abx dir>

1. Every spec main accepted (the 14 named keys, alone and under every ordered subset of modifiers) gives the same
   events on main and on the branch.
2. Odd specs the unit tests do not name: what the branch sends or why it refuses.
3. press of a lone character against `type`'s char_key_events for the same character."""
import importlib.util
import itertools
import sys

from abx import human as branch

spec = importlib.util.spec_from_file_location("main_human", sys.argv[1] + "/human.py")
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)


def run(mod, s):
    try:
        return mod.press_key_events(s)
    except ValueError as e:
        return f"ValueError: {e}"


mods = ["Shift", "Control", "Alt", "Meta"]
specs = [n for n in main._NAMED]
for r in range(1, 5):
    for combo in itertools.permutations(mods, r):
        specs += ["+".join(combo) + "+" + n for n in main._NAMED]
diff = [s for s in specs if run(main, s) != run(branch, s)]
print(f"1. old specs compared: {len(specs)}; differing between main and branch: {len(diff)} {diff[:10]}")

print("2. odd specs")
for s in ["Meta+Shift+,", "Meta+<", "Meta+[", "Meta+]", "Meta+1", "Meta+Alt+T", "Control+T", "Meta+ţ", "Meta+Ţ",
          "Meta+É", "Meta+é", "é", "É", "Shift+é", "漢", "Meta+漢", " ", " ", "Meta+ ", "Shift+ß", "Meta+Meta+k",
          "Alt+a", "Alt+e", "Alt+Shift+a", "Shift+Meta+,", "Meta+Shift+/", "Meta+?", "Meta+Shift+?", "++", "+k", "k+",
          "Shift+Shift+k", "\t", "\n", "Delete", "Shift+K"]:
    r = run(branch, s)
    if isinstance(r, str):
        print(f"   {s!r:20} -> {r}")
    else:
        print(f"   {s!r:20} -> " + " | ".join(f"{e['type']}:{e['key']!r}:{e['code']}:{e['windowsVirtualKeyCode']}:m{e['modifiers']}"
                                            + (f":text={e['text']!r}" if 'text' in e else "")
                                            + (f":cmd={e['commands']}" if 'commands' in e else "") for e in r))

print("3. lone printable ASCII character: press vs type's char_key_events")
chars = [chr(c) for c in range(33, 127)]
mism = [c for c in chars if run(branch, c) != branch.char_key_events(c)]
print(f"   {len(chars)} characters compared; differing: {len(mism)} {mism}")
