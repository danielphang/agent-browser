"""r1 reviewer: what press_key_events sends for a refused chord with a repeated modifier, and for accented letters."""
import sys
from abx import human

for spec in ["Meta+T", "Meta+Meta+T", "Meta+Meta+t", "Shift+Meta+Shift+T", "Meta+Meta+,", "Meta+Meta+ArrowUp"]:
    try:
        ev = human.press_key_events(spec)
        print(f"{spec!r}: SENT", [(e["type"], e["key"], e["code"], e["modifiers"]) for e in ev])
    except ValueError as e:
        print(f"{spec!r}: ValueError {e}")
