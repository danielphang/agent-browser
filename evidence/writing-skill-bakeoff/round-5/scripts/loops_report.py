"""Tables for the repair-loop arms (A10, A11) and the cost per finished document for every arm.
Usage: loops_report.py ROUND_DIR CHECK_PY   (writes ROUND_DIR/results/loops-tables.md and loops-summary.json)
Counts after each round use each document's latest version at that round, so a document that finished early keeps
its final text in later columns."""
import sys, os, re, json, importlib.util, statistics as st
R, CHECK = sys.argv[1], sys.argv[2]; here = os.path.dirname(os.path.abspath(__file__))
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
check, tells, leadins = load("check", CHECK), load("tells", f"{here}/tells.py"), load("leadins", f"{here}/leadins.py")
C3 = ["em_dash", "stock_phrases", "hedges", "chatbot_residue", "trailing_participle"]
def counts(body):
    c = check.scan(body); t = tells.count(body); l = leadins.scan(body)
    return {"class1": sum(len(v) for v in c.values()), "class2": t["bold_label_items"] + len(l["scaffold"]), "class3": sum(t[k] for k in C3), "words": t["words"]}
recs = json.load(open(f"{R}/results/loops.json")); usage = json.load(open(f"{R}/results/usage.json")); out = []; summary = {}
groups = sorted({(r["cell"], r["arm"]) for r in recs})
out.append("**Repair loops: review rounds per document** (8 documents per row: 4 tasks, 2 runs)\n\n| cell | arm | \"none\" at review 1 | at review 2 | at review 3 | hit the cap | mean review rounds | repairs made | problems listed per review round (1, 2, 3) |\n|---|---|---|---|---|---|---|---|---|")
for cell, arm in groups:
    g = [r for r in recs if (r["cell"], r["arm"]) == (cell, arm)]
    at = [sum(1 for r in g if r["ended"] == f"none at review {k}") for k in (1, 2, 3)]; cap = sum(r["hit_cap"] for r in g)
    items = [sum(r["reviews"][k]["items"] for r in g if len(r["reviews"]) > k) for k in range(3)]
    summary[f"{cell}/{arm}"] = {"none_at": at, "cap": cap, "mean_rounds": st.mean(r["review_rounds"] for r in g), "repairs": sum(r["repairs"] for r in g), "items": items,
                                "by_task": {r["task"] + f"-r{r['run']}": r["ended"] for r in g}}
    out.append(f"| {cell} | {arm} | {at[0]} | {at[1]} | {at[2]} | {cap} | {st.mean(r['review_rounds'] for r in g):.2f} | {sum(r['repairs'] for r in g)} | {items[0]}, {items[1]}, {items[2]} |")
out.append("\n**Repair loops: mechanical counts after each round**, sum over the 8 documents (class 1 / class 2 / class 3, then words)\n\n| cell | arm | A0 draft | after repair 1 | after repair 2 | after repair 3 (final) |\n|---|---|---|---|---|---|")
for cell, arm in groups:
    row = []
    for k in range(4):
        tot = {"class1": 0, "class2": 0, "class3": 0, "words": 0}
        for run in (1, 2):
            for pid in ("P1", "P2", "P3", "P4"):
                d = f"{R}/loop-versions/{cell}/{arm}-r{run}/{pid}"; v = max(i for i in range(k + 1) if os.path.exists(f"{d}/v{i}.md"))
                c = counts(open(f"{d}/v{v}.md").read())
                for m in tot: tot[m] += c[m]
        row.append(f'{tot["class1"]} / {tot["class2"]} / {tot["class3"]}, {tot["words"]} words'); summary[f"{cell}/{arm}"][f"after_{k}"] = tot
    out.append(f"| {cell} | {arm} | " + " | ".join(row) + " |")
def tok(k): u = usage[k]; return u["input_tokens"], u["output_tokens"]
def per_doc(cell, arm):
    """Mean input and output tokens per finished document over the 8 documents, and calls per document."""
    i = o = calls = 0
    for run in (1, 2):
        first = {"A6": "A0", "A7": "A0", "A8": "A3", "A10": "A0", "A11": "A0"}.get(arm)
        if first: a, b = tok(f"{cell}/{first}-r{run}"); i += a; o += b; calls += 1
        if arm in ("A10", "A11"):
            for r in recs:
                if (r["cell"], r["arm"], r["run"]) == (cell, arm, run):
                    for c in r["calls"]: i += c["input"]; o += c["output"]
                    calls += len(r["calls"]) 
        else: a, b = tok(f"{cell}/{arm}-r{run}"); i += a; o += b; calls += 1
    return round(i / 8), round(o / 8), calls
out.append("\n**Tokens per finished document, all calls counted** (mean over 8 documents; a single-call arm writes 4 documents per call, so each document takes a quarter of it; every clean call carries the CLI's own system prompt in its input)\n\n| cell | arm | calls for 8 documents | input tokens per document | output tokens per document | total per document |\n|---|---|---|---|---|---|")
for cell, arms in (("fable-default", ["A0", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "A11"]), ("opus-default", ["A0", "A3", "A4", "A9", "A10"])):
    for arm in arms:
        if f"{cell}/{arm}-r1" not in usage and arm not in ("A10", "A11"): continue
        i, o, n = per_doc(cell, arm); out.append(f"| {cell} | {arm} | {n} | {i:,} | {o:,} | {i + o:,} |"); summary.setdefault("tokens", {})[f"{cell}/{arm}"] = {"calls": n, "input": i, "output": o}
cost = sum(c["cost_usd"] for r in recs for c in r["calls"]); out.append(f"\nThe {sum(len(r['calls']) for r in recs)} loop calls cost ${cost:.2f}.")
open(f"{R}/results/loops-tables.md", "w").write("\n".join(out) + "\n"); json.dump(summary, open(f"{R}/results/loops-summary.json", "w"), indent=1); print("\n".join(out))
