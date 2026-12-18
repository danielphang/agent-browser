"""#169: compare abx.human._MAC_COMMANDS with Playwright's macEditingCommands (patchright's coreBundle.js, path in
argv[1]): every row whose key is one `press` accepts, insert* commands dropped (rows left empty dropped), plus
Meta+KeyA; the Escape and Tab rows (cancelOperation, complete, selectNext/PreviousKeyView) are listed as left out."""
import json, re, sys
from abx import human

src = open(sys.argv[1]).read()
body = src[src.index("macEditingCommands = {"):]
body = body[body.index("{"):body.index("};") + 1]
table = json.loads(re.sub(r",\s*}", "}", body))
keys = set(human._NAMED)
want, left_out = {}, {}
for chord, cmds in table.items():
    code = chord.split("+")[-1]
    cmds = [c[:-1] for c in ([cmds] if isinstance(cmds, str) else cmds) if not c.startswith("insert")]
    if not cmds or (code not in keys and chord != "Meta+KeyA"):
        continue
    (left_out if code in ("Escape", "Tab") else want)[chord] = " ".join(cmds)
have = human._MAC_COMMANDS
print("rows in abx:", len(have), "| matching Playwright rows:", len(want))
print("missing from abx:", {k: v for k, v in want.items() if k not in have})
print("extra in abx:", {k: v for k, v in have.items() if k not in want})
print("different:", {k: (have[k], want[k]) for k in have.keys() & want.keys() if have[k] != want[k]})
print("left out on purpose (Escape/Tab rows):", left_out)
print("MATCH" if have == want else "MISMATCH")
