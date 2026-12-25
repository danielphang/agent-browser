"""Build the round-6 tables and apply the three readout rules. Usage: tables.py ROUND6_DIR ROUND5_DIR
Reads results/cells.json, pooled.json, usage.json, scores.json and round 5's results/scores.json and usage.json.
Writes ROUND6_DIR/results/tables.md and results/readout.json. The rules are the round-6 brief's, fixed before any call ran:
1. B1 against A4, per model, round 6: gain when B1's bold-led items of any length are lower than A4's by more than the larger
   of the two cells' run-to-run gaps; safe when B1's class-1 sum <= A4's + 2 and its gate fails <= A4's + 1 of 8.
2. A3 against A4, per model, pooled 16 drafts: adequate when A3's class-1 and class-2 sums are each <= A4's + 4, its mean D3
   over rounds 5 and 6 is within 0.38 of A4's, and its gate fails <= A4's + 2 of 16 judgments.
3. B3 against A4, per model, round 6: matches on a class when its sum over 8 drafts <= A4's + 2."""
import json, sys, statistics as st
R6, R5 = sys.argv[1:3]
cells = json.load(open(f"{R6}/results/cells.json"))["round-6"]; pooled = json.load(open(f"{R6}/results/pooled.json"))
usage = json.load(open(f"{R6}/results/usage.json")); usage5 = json.load(open(f"{R5}/results/usage.json"))
s6 = json.load(open(f"{R6}/results/scores.json")); s5 = json.load(open(f"{R5}/results/scores.json"))
CELLS = [("fable-default", "Fable"), ("opus-default", "Opus")]; ARMS = ["A0", "A3", "A4", "B1", "B3"]; POOL = ["A0", "A3", "A4"]
NAMES = {"A0": "A0 brief only", "A3": "A3 six lines", "A4": "A4 `RULES.md`", "B1": "B1 `RULES.md` with the flat bold-label line", "B3": "B3 A0 draft + review with the six lines"}
out = []; readout = {}
def r6(c, a, m, parts=()):
    d = cells[c][a]; s = f'{d[m]["sum"]} ({d[m]["r1"]}+{d[m]["r2"]})'
    return s + ("; " + ", ".join(f'{lab} {d[p]["sum"]}' for lab, p in parts) if parts else "")
def pl(c, a, m, parts=()):
    if a not in POOL: return "no round-5 cell"
    d = pooled[c][a]; s = f'{d[m]["sum"]} ({"+".join(map(str, d[m]["runs"]))})'
    return s + ("; " + ", ".join(f'{lab} {d[p]["sum"]}' for lab, p in parts) if parts else "")
def table(title, m, parts=()):
    out.append(f"\n**{title}**\n\n| arm | Fable round 6 | Fable pooled | Opus round 6 | Opus pooled |\n|---|---|---|---|---|")
    for a in ARMS: out.append(f"| {NAMES[a]} | " + " | ".join(f"{r6(c, a, m, parts)} | {pl(c, a, m, parts)}" for c, _ in CELLS) + " |")
out.append("Round 6 cells give the sum over 8 drafts (run 1 + run 2). Pooled cells give the sum over 16 drafts (round 5 run 1 + run 2 + round 6 run 1 + run 2).")
table("Class 1, house rules: `check.py` hits", "class1", [("bare IDs", "bare_id"), ('"not X" forms', "not_x_but_y"), ("clefts", "cleft")])
table("Class 2, habits Claude knows and still produces: bold-led list items of any length plus scaffolding lead-ins", "class2", [("bold-led items", "bold_led_items_any_length"), ("lead-ins", "scaffold")])
table("Bold-led list items of any length alone (rule 1's measure)", "bold_led_items_any_length")
table("`tells.py`'s bold-label count, which stops at 40 characters of bold", "bold_label_items")
table("Class 2 as round 5 summed it: `tells.py`'s 40-character bold count plus lead-ins", "class2_40")
table("Class 3, habits Claude avoids by default: em dashes, stock phrases, hedges, chatbot residue, trailing participles", "class3",
      [("em dashes", "em_dash"), ("stock phrases", "stock_phrases"), ("hedges", "hedges"), ("chatbot residue", "chatbot_residue"), ("trailing participles", "trailing_participle")])
table("Words in the drafts (`tells.py`'s word count, code left out)", "words")
# judges
rows6, rows5 = s6["rows"], s5["rows"]
def J(rows, ver): r = [x for x in rows if x["version"] == ver]; return r
def fmt(r): return "no judgments" if not r else f'{sum(not x["gate"] for x in r)}/{len(r)}; {st.mean(x["D3"] for x in r):.2f}; {st.mean(x["D7"] for x in r):.2f}'
out.append("\n**Judges, run 1 of each cell: gate fails of the judgments, mean D3, mean D7.** A round-6 cell has 8 judgments (4 tasks, 2 judges). A pooled cell adds round 5's judgments of the same arm and model: 8, or 32 for Fable A0, which was an anchor in all four round-5 packets.\n\n| arm | Fable round 6 | Fable pooled | Opus round 6 | Opus pooled |\n|---|---|---|---|---|")
jd = {}
for a in ARMS:
    row = []
    for c, _ in CELLS:
        a6 = J(rows6, f"round-6/{c}/{a}"); a5 = J(rows5, f"{c}/{a}") if a in POOL else []
        jd[(c, a)] = (a6, a5); row += [fmt(a6), fmt(a5 + a6) if a in POOL else "no round-5 cell"]
    out.append(f"| {NAMES[a]} | " + " | ".join(row) + " |")
out.append("\n**Judges, round 6, by judge model: gate fails, D3, D7**\n\n| arm | Fable writer, Opus judge | Fable writer, Fable judge | Opus writer, Opus judge | Opus writer, Fable judge |\n|---|---|---|---|---|")
for a in ARMS:
    out.append(f"| {NAMES[a]} | " + " | ".join(fmt([x for x in jd[(c, a)][0] if x["judge"] == j]) for c, _ in CELLS for j in ("opus", "fable")) + " |")
out.append("\n**Anchors by packet (both judges, 8 judgments per packet): gate fails, D3, D7.** The anchors are round 5's Fable-default A0 run-1 and A5 run-1 drafts.\n\n| anchor | round 5 packet 1 | packet 2 | packet 3 | packet 4 | round 6 packet 1 (Fable versions) | round 6 packet 2 (Opus versions) |\n|---|---|---|---|---|---|---|")
anch = {}
for a, lab in (("A0", "A0 brief only"), ("A5", "A5 `SKILL.md`")):
    cellsA = [fmt([x for x in J(rows5, f"fable-default/{a}") if x["packet"] == f"packet-{p}"]) for p in (1, 2, 3, 4)] + [fmt([x for x in J(rows6, f"round-5/fable-default/{a}") if x["packet"] == f"packet-{p}"]) for p in (1, 2)]
    anch[a] = cellsA; out.append(f"| {lab} | " + " | ".join(cellsA) + " |")
out.append("\n**Anchors by judge agent, round 6: gate fails, D3, D7 (4 judgments each)**\n\n| anchor | Opus judge, packet 1 | Fable judge, packet 1 | Opus judge, packet 2 | Fable judge, packet 2 |\n|---|---|---|---|---|")
for a in ("A0", "A5"):
    out.append(f"| {a} | " + " | ".join(fmt([x for x in J(rows6, f"round-5/fable-default/{a}") if x["packet"] == f"packet-{p}" and x["judge"] == j]) for p in (1, 2) for j in ("opus", "fable")) + " |")
allr = [x for x in rows6]; agree = 0; n = 0
for p in ("packet-1", "packet-2"):
    for t in ("P1", "P2", "P3", "P4"):
        for lab in "ABCDEFG":
            g = [x["gate"] for x in allr if x["packet"] == p and x["task"] == t and x["label"] == lab]; n += 1; agree += g[0] == g[1]
out.append(f"\nThe two judge models agreed on the gate for {agree} of {n} judged copies. Gate fails per judge agent, of 28: " + ", ".join(f'{j} judge packet {p}: {sum(not x["gate"] for x in allr if x["judge"] == j and x["packet"] == f"packet-{p}")}' for p in (1, 2) for j in ("opus", "fable")) + ".")
# readout rules
out.append("\n**Readout rule 1: the flat bold-label line (B1 against A4), round 6, per model**\n\n| model | bold-led items, A4 | B1 | drop | larger run-to-run gap | gain? | class 1, A4 | B1 | gate fails of 8, A4 | B1 | safe? |\n|---|---|---|---|---|---|---|---|---|---|---|")
for c, lab in CELLS:
    a4, b1 = cells[c]["A4"], cells[c]["B1"]; m = "bold_led_items_any_length"; drop = a4[m]["sum"] - b1[m]["sum"]; gap = max(a4[m]["gap"], b1[m]["gap"])
    g4, gb = sum(not x["gate"] for x in jd[(c, "A4")][0]), sum(not x["gate"] for x in jd[(c, "B1")][0])
    gain = drop > gap; safe = b1["class1"]["sum"] <= a4["class1"]["sum"] + 2 and gb <= g4 + 1
    readout[f"rule1/{c}"] = {"A4_bold": a4[m], "B1_bold": b1[m], "drop": drop, "larger_gap": gap, "gain": gain, "A4_class1": a4["class1"], "B1_class1": b1["class1"], "A4_gate_fails": g4, "B1_gate_fails": gb, "safe": safe}
    out.append(f'| {lab} | {r6(c, "A4", m)} | {r6(c, "B1", m)} | {drop} | {gap} | {"yes" if gain else "no"} | {r6(c, "A4", "class1")} | {r6(c, "B1", "class1")} | {g4} | {gb} | {"yes" if safe else "no"} |')
out.append("\n**Readout rule 2: the six lines alone (A3 against A4), pooled 16 drafts and 16 judgments, per model**\n\n| model | class 1, A3 | A4 | within +4? | class 2, A3 | A4 | within +4? | mean D3, A3 | A4 | within 0.38? | gate fails of 16, A3 | A4 | within +2? | adequate? |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for c, lab in CELLS:
    p3, p4 = pooled[c]["A3"], pooled[c]["A4"]; j3 = jd[(c, "A3")][0] + jd[(c, "A3")][1]; j4 = jd[(c, "A4")][0] + jd[(c, "A4")][1]; assert len(j3) == len(j4) == 16
    d3, d4 = st.mean(x["D3"] for x in j3), st.mean(x["D3"] for x in j4); g3, g4 = sum(not x["gate"] for x in j3), sum(not x["gate"] for x in j4)
    t = [p3["class1"]["sum"] <= p4["class1"]["sum"] + 4, p3["class2"]["sum"] <= p4["class2"]["sum"] + 4, abs(d3 - d4) <= 0.38, g3 <= g4 + 2]
    readout[f"rule2/{c}"] = {"A3_class1": p3["class1"], "A4_class1": p4["class1"], "A3_class2": p3["class2"], "A4_class2": p4["class2"], "A3_D3": d3, "A4_D3": d4, "A3_gate_fails": g3, "A4_gate_fails": g4, "tests": t, "adequate": all(t)}
    y = lambda b: "yes" if b else "no"
    out.append(f'| {lab} | {pl(c, "A3", "class1")} | {pl(c, "A4", "class1")} | {y(t[0])} | {pl(c, "A3", "class2")} | {pl(c, "A4", "class2")} | {y(t[1])} | {d3:.2f} | {d4:.2f} | {y(t[2])} | {g3} | {g4} | {y(t[3])} | {y(all(t))} |')
out.append("\n**Readout rule 3: the review pass with the six lines (B3 against A4), round 6, per model**\n\n| model | class | B3 | A4 | match line (A4 + 2) | matches? |\n|---|---|---|---|---|---|")
for c, lab in CELLS:
    for m, k in (("class1", "1"), ("class2", "2"), ("class3", "3")):
        b, a = cells[c]["B3"][m]["sum"], cells[c]["A4"][m]["sum"]; readout[f"rule3/{c}/{m}"] = {"B3": cells[c]["B3"][m], "A4": cells[c]["A4"][m], "match": b <= a + 2}
        out.append(f'| {lab} | {k} | {r6(c, "B3", m)} | {r6(c, "A4", m)} | {a + 2} | {"yes" if b <= a + 2 else "no"} |')
out.append("\n**B3 against the A0 draft it reviewed: words in the 8 documents** (`tells.py`'s count, then whitespace-separated words of the draft text)\n\n| model | A0 draft | B3 | change | A0 draft, whitespace words | B3 | change |\n|---|---|---|---|---|---|---|")
for c, lab in CELLS:
    a, b = cells[c]["A0"], cells[c]["B3"]
    out.append(f'| {lab} | {r6(c, "A0", "words")} | {r6(c, "B3", "words")} | {100 * (b["words"]["sum"] / a["words"]["sum"] - 1):+.1f}% | {r6(c, "A0", "words_ws")} | {r6(c, "B3", "words_ws")} | {100 * (b["words_ws"]["sum"] / a["words_ws"]["sum"] - 1):+.1f}% |')
    readout[f"words/{c}"] = {"A0": a["words"], "B3": b["words"], "A0_ws": a["words_ws"], "B3_ws": b["words_ws"]}
out.append("\n**Tokens per finished document, every call counted** (round 5's method: a call writes four documents, so each takes a quarter of it; B3 adds its A0 call to its review call)\n\n| arm | calls for 8 documents | input tokens per document | output tokens per document | total |\n|---|---|---|---|---|")
def tok(c, names, u=usage): return [sum(u[f"{c}/{n}"][k] for n in names) / 8 for k in ("input_tokens", "output_tokens")]
for c, lab in CELLS:
    for a in ARMS:
        names = [f"{a}-r1", f"{a}-r2"] + (["A0-r1", "A0-r2"] if a == "B3" else []); i, o = tok(c, names)
        readout[f"tokens/{c}/{a}"] = {"calls": len(names), "input_per_doc": i, "output_per_doc": o, "total_per_doc": i + o}
        out.append(f"| {lab} {NAMES[a]} | {len(names)} | {round(i):,} | {round(o):,} | {round(i + o):,} |")
out.append("\n**Usage per call: input tokens, output tokens (thinking tokens), seconds, cost**\n\n| call | Fable run 1 | Fable run 2 | Opus run 1 | Opus run 2 |\n|---|---|---|---|---|")
for a in ARMS:
    out.append(f"| {a} | " + " | ".join(f'{u["input_tokens"]:,}, {u["output_tokens"]:,} ({u["thinking_tokens"]:,}), {round(u["duration_ms"] / 1000)} s, ${u["cost_usd"]:.2f}' for c, _ in CELLS for r in (1, 2) for u in [usage[f"{c}/{a}-r{r}"]]) + " |")
cc = json.load(open(f"{R6}/runs/clean-check/answer-before.json"))["total_cost_usd"]
out.append(f'\nThe {len(usage)} drafting and review calls cost ${sum(u["cost_usd"] for u in usage.values()):.2f}. The clean-session test question cost ${cc:.2f}. The four judge agents ran through the Agent tool, which reports no cost.')
readout["cost"] = {"calls": len(usage), "usd": sum(u["cost_usd"] for u in usage.values()), "clean_check_usd": cc}
json.dump(readout, open(f"{R6}/results/readout.json", "w"), indent=1)
open(f"{R6}/results/tables.md", "w").write("\n".join(out).strip() + "\n"); print("\n".join(out))
