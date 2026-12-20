"""rvf1 verifier: is RR1-1 (a repeated modifier gets a refused chord past _RESERVED) closed at HEAD?

1. The reviewer's specs and a few more: press_key_events raises `unknown key`, and the real `abx press` CLI exits 2
   with `unknown key` (argparse refuses before any Chrome is touched).
2. Exhaustive: every spec of 0-4 modifiers (repeats and any order allowed) over every named key, printable ASCII
   character and uppercase letter. For each spec the branch accepts, read the chord off the events it would send
   (modifier bits on the main key's down, plus its code) and check it is not in _RESERVED, and that no modifier goes
   down twice. This is the property RR1-1 broke, measured on the events, not on the chord name the code builds.
3. Main vs branch: every spec origin/main accepts sends the same events on the branch, except where listed.
Usage: uv run --project abx python check_rr1_1.py <origin/main human.py>
"""
import importlib.util
import itertools
import string
import subprocess
import sys

from abx import human

spec = importlib.util.spec_from_file_location("human_main", sys.argv[1])
main_human = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main_human)

BITS = {1: "Alt", 2: "Control", 4: "Meta", 8: "Shift"}
fails = []

print("== 1. RR1-1 specs ==")
rr = ["Meta+Meta+T", "Meta+Meta+t", "Meta+Meta+,", "Shift+Meta+Shift+T", "Meta+Shift+Meta+T", "Meta+Meta+Meta+T",
      "Control+Meta+Meta+w", "Shift+Shift+k", "Meta+Meta+ArrowUp", "Shift+Shift+Tab", "Alt+Alt+a"]
for s in rr:
    try:
        ev = human.press_key_events(s)
        print(f"{s!r}: SENT {[(e['type'], e['code'], e['modifiers']) for e in ev]}")
        fails.append(f"accepted {s}")
    except ValueError as e:
        print(f"{s!r}: ValueError {e}")
        if "unknown key" not in str(e):
            fails.append(f"wrong error {s}")
    p = subprocess.run(["abx", "press", s], capture_output=True, text=True)
    print(f"  $ abx press {s}  -> exit {p.returncode}; stderr: {p.stderr.strip().splitlines()[-1]}")
    if p.returncode != 2 or "unknown key" not in p.stderr:
        fails.append(f"cli {s}")
for s in ["Meta+T", "Meta+t", "Shift+Meta+T", "Meta+,"]:
    try:
        human.press_key_events(s)
        fails.append(f"accepted reserved {s}")
        print(f"{s!r}: SENT")
    except ValueError as e:
        print(f"{s!r}: ValueError {e}")

print("\n== 2. exhaustive: events of every accepted spec ==")
mods = list(human._MODS)
keys = list(human._NAMED) + [c for c in string.printable if c.isprintable()] + list(string.ascii_uppercase)
keys = list(dict.fromkeys(keys))
total = accepted = refused_repeat = 0
main_acc = same = 0
diffs = []
for n in range(5):
    for seq in itertools.product(mods, repeat=n):
        for k in keys:
            s = "+".join(list(seq) + [k])
            total += 1
            try:
                ev = human.press_key_events(s)
            except ValueError as e:
                ev = None
                if len(set(seq)) < len(seq):
                    refused_repeat += 1
            if ev is not None:
                accepted += 1
                if len(set(seq)) < len(seq):
                    fails.append(f"accepted repeated {s}")
                main_down = next(e for e in ev if e["type"] in ("keyDown", "rawKeyDown")
                                 and e["code"] not in human._LEFT_MODIFIERS)
                names = [BITS[b] for b in (8, 2, 1, 4) if main_down["modifiers"] & b]
                chord = "+".join(names + [main_down["code"]])
                if chord in human._RESERVED:
                    fails.append(f"reserved sent {s} as {chord}")
                held = []
                for e in ev:
                    if e["code"] in human._LEFT_MODIFIERS:
                        if e["type"] == "rawKeyDown":
                            if e["code"] in held:
                                fails.append(f"double keydown {s}")
                            held.append(e["code"])
                        else:
                            held.remove(e["code"])
                if held:
                    fails.append(f"modifier left down {s}")
            try:
                mev = main_human.press_key_events(s)
            except ValueError:
                mev = None
            if mev is not None:
                main_acc += 1
                if mev == ev:
                    same += 1
                else:
                    diffs.append((s, "refused on branch" if ev is None else "different events"))
print(f"specs tried: {total}; branch accepts {accepted}; repeated-modifier specs refused: {refused_repeat}")
print(f"accepted specs whose events carry a _RESERVED chord: "
      f"{sum(f.startswith('reserved sent') for f in fails)}")
print(f"accepted specs with a modifier keydown twice: {sum(f.startswith('double') for f in fails)}")

print("\n== 3. main vs branch on specs origin/main accepts ==")
print(f"origin/main accepts {main_acc}; branch sends identical events for {same}; differ: {len(diffs)}")
for s, why in diffs:
    print(f"  {s!r}: {why}")

print("\nFAILS:", fails or "none")
sys.exit(1 if fails else 0)
