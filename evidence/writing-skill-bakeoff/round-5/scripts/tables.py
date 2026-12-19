"""Build the round-5 tables from results/cells.json, results/usage.json and results/scores.json.
Usage: tables.py ROUND_DIR   (writes ROUND_DIR/results/tables.md)
Readout rule, fixed before the runs: an arm matches on a class when its count summed over 8 drafts is at most
max(A4's, A5's) + 2 in the same column. A5 ran only at Fable's default effort, so the other columns use A4's count."""
import json, sys, statistics as st
R = sys.argv[1]; cells = json.load(open(f"{R}/results/cells.json")); usage = json.load(open(f"{R}/results/usage.json"))
try: scores = json.load(open(f"{R}/results/scores.json"))["versions"]
except FileNotFoundError: scores = {}
COLS = ["fable-default", "fable-low", "fable-high", "opus-default"]; ARMS = [f"A{i}" for i in range(12)]
NAMES = {"A0": "A0 brief only", "A1": "A1 generic nudge (13 words)", "A2": "A2 named sources (22 words)", "A3": "A3 habits named (72 words)",
         "A4": "A4 `RULES.md` (455 words)", "A5": "A5 `SKILL.md` (2,398 words)", "A6": "A6 A0 draft + self-review", "A7": "A7 A0 draft + checker loop",
         "A8": "A8 A3 draft + self-review", "A9": "A9 rules the model wrote", "A10": "A10 A0 draft + repair loop, generated rules",
         "A11": "A11 A0 draft + repair loop, generated rules + house rules"}
out = []
def thr(col, m): return max(cells[col][a][m]["sum"] for a in ("A4", "A5") if a in cells[col]) + 2
def table(title, m, parts):
    out.append(f"\n**{title}**\n\n| arm | Fable default | Fable low | Fable high | Opus default |\n|---|---|---|---|---|")
    for a in ARMS:
        row = []
        for c in COLS:
            if a not in cells[c]: row.append("not run"); continue
            d = cells[c][a]; s = f'{d[m]["sum"]} ({d[m]["r1"]}+{d[m]["r2"]})'
            if parts: s += "; " + ", ".join(f'{lab} {d[p]["sum"]}' for lab, p in parts)
            if a not in ("A4", "A5") and d[m]["sum"] <= thr(c, m): s = "**" + s + "**"
            row.append(s)
        out.append(f"| {NAMES[a]} | " + " | ".join(row) + " |")
    out.append("| match line: max(A4, A5) + 2 | " + " | ".join(str(thr(c, m)) for c in COLS) + " |")
table("Class 1, house rules: `check.py` hits, sum over 8 drafts (run 1 + run 2)", "class1", [("bare IDs", "bare_id"), ("\"not X\" forms", "not_x_but_y"), ("clefts", "cleft")])
table("Class 2, habits Claude knows and still produces: bold-label items plus scaffolding lead-ins, sum over 8 drafts (run 1 + run 2)", "class2", [("bold labels", "bold_label_items"), ("lead-ins", "scaffold")])
table("Class 3, habits Claude avoids by default: em dashes, stock phrases, hedges, chatbot residue, trailing participles, sum over 8 drafts (run 1 + run 2)", "class3", [])
# cross-check: bold-led items of any length + lead-ins
out.append("\n**Class 2 cross-check: bold-led list items of any length plus lead-ins** (`tells.py` counts a bold lead-in only up to 40 characters)\n\n| arm | Fable default | Fable low | Fable high | Opus default |\n|---|---|---|---|---|")
def x(c, a): d = cells[c][a]; return d["bold_led_items_any_length"]["sum"] + d["scaffold"]["sum"]
for a in ARMS:
    out.append(f"| {NAMES[a]} | " + " | ".join("not run" if a not in cells[c] else f'{x(c, a)} ({cells[c][a]["bold_led_items_any_length"]["r1"] + cells[c][a]["scaffold"]["r1"]}+{cells[c][a]["bold_led_items_any_length"]["r2"] + cells[c][a]["scaffold"]["r2"]})' for c in COLS) + " |")
out.append("| match line | " + " | ".join(str(max(x(c, a) for a in ("A4", "A5") if a in cells[c]) + 2) for c in COLS) + " |")
if scores:
    out.append("\n**Judges, run 1 of each cell: gate fails of 8 judgments (4 tasks, 2 judges), mean D3 and mean D7.** The two anchors have 8 judgments per packet.\n\n| arm | Fable default | Fable low | Fable high | Opus default |\n|---|---|---|---|---|")
    for a in ARMS:
        row = []
        for c in COLS:
            v = scores.get(f"{c}/{a}"); row.append("not run" if not v else f'{v["gate_fails"]}/{v["n"]} fails; D3 {v["D3"]:.2f}; D7 {v["D7"]:.2f}')
        out.append(f"| {NAMES[a]} | " + " | ".join(row) + " |")
    out.append("\n**Judges, by judge model (Fable-default column)**\n\n| arm | Opus judge: fails, D3, D7 | Fable judge: fails, D3, D7 |\n|---|---|---|")
    for a in ARMS:
        if f"fable-default/{a}" not in scores: continue
        v = scores[f"fable-default/{a}"]["per_judge"]
        out.append(f"| {NAMES[a]} | " + " | ".join(f'{v[j]["gate_fails"]}/{v[j]["n"]}; {v[j]["D3"]:.2f}; {v[j]["D7"]:.2f}' for j in ("opus", "fable")) + " |")
    out.append("\n**Anchors by packet (both judges)**\n\n| anchor | by packet |\n|---|---|")
    for a in ("A0", "A5"):
        v = scores[f"fable-default/{a}"]["per_packet"]
        out.append(f"| {NAMES[a]} | " + " | ".join(f'{p}: {v[p]["gate_fails"]}/8 fails; D3 {v[p]["D3"]:.2f}; D7 {v[p]["D7"]:.2f}' for p in sorted(v)) + " |")
out.append("\n**Effort on Fable: low against high, sum over 8 drafts (run 1 + run 2), and mean tokens per run**\n\n| arm | class | low | high | gap | largest run-to-run gap | effect? | output tokens low | output tokens high | thinking tokens low | thinking tokens high |\n|---|---|---|---|---|---|---|---|---|---|---|")
def tok(c, a, k): return round(st.mean(usage[f"{c}/{a}-r{r}"][k] for r in (1, 2)))
for a in ("A0", "A1", "A3", "A4"):
    for m, lab in (("class1", "1"), ("class2", "2"), ("class3", "3")):
        lo, hi = cells["fable-low"][a][m], cells["fable-high"][a][m]; gap = abs(lo["sum"] - hi["sum"]); rg = max(lo["gap"], hi["gap"])
        out.append(f'| {a} | {lab} | {lo["sum"]} ({lo["r1"]}+{lo["r2"]}) | {hi["sum"]} ({hi["r1"]}+{hi["r2"]}) | {gap} | {rg} | {"yes" if gap > rg else "no"} | '
                   f'{tok("fable-low", a, "output_tokens")} | {tok("fable-high", a, "output_tokens")} | {tok("fable-low", a, "thinking_tokens")} | {tok("fable-high", a, "thinking_tokens")} |')
out.append("\n**Usage per run: output tokens (thinking tokens), seconds**\n\n| arm | Fable default r1 | r2 | Fable low r1 | r2 | Fable high r1 | r2 | Opus default r1 | r2 |\n|---|---|---|---|---|---|---|---|---|")
for a in ARMS:
    row = []
    for c in COLS:
        for r in (1, 2):
            u = usage.get(f"{c}/{a}-r{r}"); row.append("not run" if not u else f'{u["output_tokens"]} ({u["thinking_tokens"]}), {round(u["duration_ms"] / 1000)} s')
    out.append(f"| {a} | " + " | ".join(row) + " |")
out.append(f'\nTotal cost of the {len(usage)} calls: ${sum(u["cost_usd"] for u in usage.values()):.2f}. A6, A7 and A8 rows give the second call only. A10 and A11 are in loops-tables.md.')
open(f"{R}/results/tables.md", "w").write("\n".join(out).strip() + "\n"); print("\n".join(out))
