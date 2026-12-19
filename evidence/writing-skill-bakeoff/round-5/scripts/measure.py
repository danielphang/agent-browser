"""Mechanical counts for every draft, by rule class. Usage: measure.py ROUND_DIR CHECK_PY
Class 1 (house rules): check.py's clefts, "not X" forms and bare IDs.
Class 2 (habits Claude knows and still produces): bold-label list items (round-5 tells.py) and scaffolding lead-ins (leadins.py).
  bold_led_items_any_length is a cross-check outside the class sums: tells.py counts a bold lead-in only up to 40 characters long.
Class 3 (habits Claude avoids by default): em dashes, stock phrases, hedges, chatbot residue, trailing participles (round-5 tells.py).
Writes ROUND_DIR/results/counts.json (per draft) and cells.json (per cell and arm: run 1, run 2, sum over the 8 drafts, run-to-run gap)."""
import sys, os, re, json, importlib.util
R, CHECK = sys.argv[1], sys.argv[2]; here = os.path.dirname(os.path.abspath(__file__))
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
check, tells, leadins = load("check", CHECK), load("tells", f"{here}/tells.py"), load("leadins", f"{here}/leadins.py")
C3 = ["em_dash", "stock_phrases", "hedges", "chatbot_residue", "trailing_participle"]
def secs(t):
    p = re.split(r"^## (P\d+)\s*$", t, flags=re.M); return {p[i]: p[i+1] for i in range(1, len(p), 2)}
counts = {}
for cell in sorted(os.listdir(f"{R}/drafts")):
    for f in sorted(os.listdir(f"{R}/drafts/{cell}")):
        s = secs(open(f"{R}/drafts/{cell}/{f}").read()); assert list(s) == ["P1", "P2", "P3", "P4"], (cell, f, list(s))
        for pid, body in s.items():
            c = {k: len(v) for k, v in check.scan(body).items()}; t = tells.count(body); l = leadins.scan(body)
            anyb = len(re.findall(r"^\s*(?:[-*]|\d+\.)\s+\*\*[^*]+\*\*", body, flags=re.M))  # tells.py stops at 40 characters of bold
            counts[f"{cell}/{f[:-3]}/{pid}"] = {**c, "class1": sum(c.values()), "bold_label_items": t["bold_label_items"], "bold_led_items_any_length": anyb,
                "scaffold": len(l["scaffold"]), "colon_leadins": len(l["colon_leadins"]), "class2": t["bold_label_items"] + len(l["scaffold"]),
                **{k: t[k] for k in C3}, "class3": sum(t[k] for k in C3), "words": t["words"]}
json.dump(counts, open(f"{R}/results/counts.json", "w"), indent=1)
KEYS = ["class1", "cleft", "not_x_but_y", "bare_id", "class2", "bold_label_items", "bold_led_items_any_length", "scaffold", "colon_leadins", "class3", *C3, "words"]
cells = {}
for k, c in counts.items():
    cell, name, pid = k.split("/"); arm, run = name.split("-")
    d = cells.setdefault(cell, {}).setdefault(arm, {m: {"r1": 0, "r2": 0} for m in KEYS})
    for m in KEYS: d[m][run] += c[m]
for cell in cells.values():
    for arm in cell.values():
        for m in KEYS: arm[m]["sum"] = arm[m]["r1"] + arm[m]["r2"]; arm[m]["gap"] = abs(arm[m]["r1"] - arm[m]["r2"])
json.dump(cells, open(f"{R}/results/cells.json", "w"), indent=1)
for cell, arms in cells.items():
    print(f"\n{cell}: sum over 8 drafts (run 1 + run 2)")
    for arm, d in sorted(arms.items()):
        print(f"  {arm}  " + "  ".join(f"{m}={d[m]['sum']}({d[m]['r1']}+{d[m]['r2']})" for m in ["class1", "not_x_but_y", "bare_id", "class2", "bold_label_items", "bold_led_items_any_length", "scaffold", "class3", "words"]))
