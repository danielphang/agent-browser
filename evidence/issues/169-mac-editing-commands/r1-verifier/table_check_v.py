"""#169 verifier, independent of r1-coder/table_check.py: rebuild what Playwright's _commandsForCode returns for every
chord `abx press` can send (each subset of Shift/Control/Alt/Meta x each named key) and compare with
abx.human.press_key_events' main down. Usage: uv run --project abx python table_check_v.py <coreBundle.js>"""
import itertools, re, sys
from abx import human

src = open(sys.argv[1]).read()
start = src.index("macEditingCommands = {")
lit = src[src.index("{", start):src.index("};", start) + 1]
table = {}
for k, v in re.findall(r'"([^"]+)":\s*(\[[^\]]*\]|"[^"]*")', lit):
    table[k] = re.findall(r'"([^"]*)"', v) if v.startswith("[") else [v.strip('"')]
print("Playwright rows parsed:", len(table))

def playwright(mods, code):
    shortcut = "+".join([m for m in ("Shift", "Control", "Alt", "Meta") if m in mods] + [code])
    return [c[:-1] for c in table.get(shortcut, []) if not c.startswith("insert")]

def pw_text(mods, text):  # crInput keyboard: no text unless no modifier or Shift alone
    return text if text and (not mods or set(mods) == {"Shift"}) else None

bad, n = [], 0
for r in range(5):
    for mods in itertools.permutations(("Shift", "Control", "Alt", "Meta"), r):
        for name, (key, kc, text) in human._NAMED.items():
            ev = human.press_key_events("+".join([*mods, name]))
            main = [e for e in ev if e["code"] == name and e["type"] != "keyUp"]
            assert len(main) == 1
            d = main[0]
            want_c, want_t = playwright(mods, name), pw_text(mods, text)
            got_c, got_t = d.get("commands", []), d.get("text")
            others = [e for e in ev if e is not d and (e.get("commands") or e.get("text"))]
            n += 1
            if got_c != want_c or got_t != want_t or others or d["type"] != ("keyDown" if want_t else "rawKeyDown"):
                bad.append(("+".join([*mods, name]), got_c, want_c, got_t, want_t, d["type"], others))
print("chords compared (all modifier orders):", n)
print("mismatches:", len(bad))
for b in bad:
    print("  ", b)
clear = human.clear_key_events()
print("clear_key_events selectAll:", [e.get("commands") for e in clear if e.get("commands")], "Playwright Meta+KeyA:",
      playwright(("Meta",), "KeyA"))
print("Escape/Tab rows abx does not send:", {k: v for k, v in table.items() if k.split("+")[-1] in ("Escape", "Tab")})
