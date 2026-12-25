"""Mechanical counts for every round-6 draft, by rule class, and the same counts pooled with round 5's same arm and model.
Usage: measure.py ROUND6_DIR ROUND5_DIR CHECK_PY
Round 5's measure.py method, with one change the round-6 brief set: class 2 counts bold-led list items of ANY length
plus scaffolding lead-ins (round 5 summed tells.py's count, which stops at 40 characters of bold). tells.py's
40-character count is kept beside it as bold_label_items.
Class 1: check.py's clefts, "not X" forms and bare IDs. Class 3: tells.py's em dashes, stock phrases, hedges,
chatbot residue and trailing participles (round-5 copy of tells.py).
Writes ROUND6_DIR/results/counts.json (per draft, both rounds), cells.json (per round, cell and arm: run 1, run 2,
sum, run-to-run gap) and pooled.json (A0, A3, A4: round 5 + round 6, 16 drafts, with all four runs)."""
import sys, os, re, json, importlib.util
R6, R5, CHECK = sys.argv[1:4]; here = os.path.dirname(os.path.abspath(__file__))
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
check, tells, leadins = load("check", CHECK), load("tells", f"{here}/tells.py"), load("leadins", f"{here}/leadins.py")
C3 = ["em_dash", "stock_phrases", "hedges", "chatbot_residue", "trailing_participle"]
CELLS = ["fable-default", "opus-default"]; POOL = ["A0", "A3", "A4"]
def secs(t):
    p = re.split(r"^## (P\d+)\s*$", t, flags=re.M); return {p[i]: p[i+1] for i in range(1, len(p), 2)}
def measure(body):
    c = {k: len(v) for k, v in check.scan(body).items()}; t = tells.count(body); l = leadins.scan(body)
    anyb = len(re.findall(r"^\s*(?:[-*]|\d+\.)\s+\*\*[^*]+\*\*", body, flags=re.M))  # round 5's any-length pattern
    return {**c, "class1": sum(c.values()), "bold_led_items_any_length": anyb, "bold_label_items": t["bold_label_items"],
            "scaffold": len(l["scaffold"]), "colon_leadins": len(l["colon_leadins"]), "class2": anyb + len(l["scaffold"]),
            "class2_40": t["bold_label_items"] + len(l["scaffold"]),
            **{k: t[k] for k in C3}, "class3": sum(t[k] for k in C3), "words": t["words"], "words_ws": len(body.split())}
counts = {}
for rnd, R in (("round-6", R6), ("round-5", R5)):
    for cell in CELLS:
        for f in sorted(os.listdir(f"{R}/drafts/{cell}")):
            arm = f.split("-")[0]
            if rnd == "round-5" and arm not in POOL: continue
            s = secs(open(f"{R}/drafts/{cell}/{f}").read()); assert list(s) == ["P1", "P2", "P3", "P4"], (rnd, cell, f, list(s))
            for pid, body in s.items(): counts[f"{rnd}/{cell}/{f[:-3]}/{pid}"] = measure(body)
json.dump(counts, open(f"{R6}/results/counts.json", "w"), indent=1)
KEYS = ["class1", "cleft", "not_x_but_y", "bare_id", "class2", "bold_led_items_any_length", "scaffold", "class2_40", "bold_label_items", "colon_leadins", "class3", *C3, "words", "words_ws"]
cells = {}
for k, c in counts.items():
    rnd, cell, name, pid = k.split("/"); arm, run = name.split("-")
    d = cells.setdefault(rnd, {}).setdefault(cell, {}).setdefault(arm, {m: {"r1": 0, "r2": 0} for m in KEYS})
    for m in KEYS: d[m][run] += c[m]
for rnd in cells.values():
    for cell in rnd.values():
        for arm in cell.values():
            for m in KEYS: arm[m]["sum"] = arm[m]["r1"] + arm[m]["r2"]; arm[m]["gap"] = abs(arm[m]["r1"] - arm[m]["r2"])
json.dump(cells, open(f"{R6}/results/cells.json", "w"), indent=1)
pooled = {cell: {arm: {m: {"runs": [cells["round-5"][cell][arm][m]["r1"], cells["round-5"][cell][arm][m]["r2"], cells["round-6"][cell][arm][m]["r1"], cells["round-6"][cell][arm][m]["r2"]]}
                       for m in KEYS} for arm in POOL} for cell in CELLS}
for cell in pooled.values():
    for arm in cell.values():
        for d in arm.values(): d["sum"] = sum(d["runs"]); d["spread"] = max(d["runs"]) - min(d["runs"])
json.dump(pooled, open(f"{R6}/results/pooled.json", "w"), indent=1)
# cross-check: the round-5 drafts recounted here must equal round 5's own cells.json
old = json.load(open(f"{R5}/results/cells.json"))
for cell in CELLS:
    for arm in POOL:
        for m in ("class1", "bare_id", "not_x_but_y", "cleft", "bold_label_items", "bold_led_items_any_length", "scaffold", "class3"):
            a, b = cells["round-5"][cell][arm][m], old[cell][arm][m]; assert (a["r1"], a["r2"]) == (b["r1"], b["r2"]), (cell, arm, m, a, b)
print("round-5 recount equals round-5/results/cells.json")
SHOW = ["class1", "cleft", "not_x_but_y", "bare_id", "class2", "bold_led_items_any_length", "scaffold", "bold_label_items", "class3", "words"]
for cell in CELLS:
    print(f"\n{cell}, round 6: sum over 8 drafts (run 1 + run 2)")
    for arm, d in sorted(cells["round-6"][cell].items()):
        print(f"  {arm}  " + "  ".join(f"{m}={d[m]['sum']}({d[m]['r1']}+{d[m]['r2']})" for m in SHOW))
    print(f"{cell}, pooled with round 5: sum over 16 drafts (round 5 run 1 + run 2 + round 6 run 1 + run 2)")
    for arm, d in pooled[cell].items():
        print(f"  {arm}  " + "  ".join(f"{m}={d[m]['sum']}({'+'.join(map(str, d[m]['runs']))})" for m in SHOW))
