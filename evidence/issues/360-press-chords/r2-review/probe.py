"""r2 review edge probes of human.press_key_events at the branch head (run: uv run --project abx python <this>)."""
from abx import human

def show(spec):
    try:
        ev = human.press_key_events(spec)
        main = [e for e in ev if e["code"] not in human._LEFT_MODIFIERS]
        mods = [e["key"] for e in ev if e["code"] in human._LEFT_MODIFIERS and e["type"] == "rawKeyDown"]
        m = main[0]
        print(f"{spec!r:28} SENT mods={mods} key={m['key']!r} code={m['code']!r} kc={m['windowsVirtualKeyCode']} "
              f"bits={m['modifiers']} text={m.get('text')!r} commands={m.get('commands')}")
    except ValueError as e:
        print(f"{spec!r:28} REFUSED {e}")

for s in ["Meta+é", "Meta+É", "Meta+E", "Meta+ť", "Meta+Ť", "Meta+ẃ", "Meta+ł", "Meta+ß", "Meta+Ｔ",
          "Shift+é", "Shift+ß", "Control+Shift+é", "Meta+ ", "Meta+Space", "Meta++", "+", "Shift++",
          "Meta+<", "Meta+Shift+,", "Meta+Shift+<", "Alt+Meta+T", "Control+Meta+T", "Meta+1", "Meta+Shift+w",
          "delete", "Meta+delete", "space", "Meta+\t", "\t", "Meta+Shift+a"]:
    show(s)
