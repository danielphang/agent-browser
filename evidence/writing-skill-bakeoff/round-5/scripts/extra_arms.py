"""Round-5 arms added by the owner: rules a model writes from its own knowledge (A9) and a writer-reviewer repair
loop (A10, A11). Every call is a clean `claude -p --setting-sources "" --tools ""` from ROUND_DIR/clean.
Usage: extra_arms.py ROUND_DIR gen         one call per model writes its rules -> arm-text/A9-generated-rules.<model>.md
       extra_arms.py ROUND_DIR a9-prompts  the A9 drafting prompts (the brief plus that model's rules, wrapped as A4's are)
       extra_arms.py ROUND_DIR loops       A10 (fable, opus) and A11 (fable): one loop per document, 6 loops at once
A10: start from the A0 draft of the same cell and run. A reviewer call gets the task, the draft and the model's
generated rules, and lists each violation with the quoted text, or answers "none". A writer call gets the task, the
draft and the list, and repairs only those items. Repeat until "none", at most 3 review rounds. A repair follows
every review that lists something, so a document that reaches the cap ends on a repair no reviewer saw.
A11: the same, with the four house-rule lines of A3 appended to the reviewer's rules."""
import sys, os, re, json, subprocess, time, concurrent.futures as cf
R, stage = sys.argv[1], sys.argv[2]
MODELS = {"fable-default": "fable", "opus-default": "opus"}
GEN = ("Write the rules a strict editor would apply so that a technical document (PR description, issue, report section, reply to a project "
       "owner) is clear on the first read and free of AI-writing habits. Rules only, each one line.\n")
HARD = ("Hard rules (these override any other guidance in this prompt):\n"
        "- Add nothing beyond the provided facts. Use only facts in the material: do not add facts, causes, examples, numbers, names, actors, "
        "promises or claims it lacks, even true ones. Do not change any fact, number, name, command, path, identifier, condition, negation or "
        "level of certainty. You may leave out material the reader does not need.\n"
        "- Write Markdown. Keep commands, paths and identifiers exact.\n\n")
def secs(t):
    p = re.split(r"^## (P\d+)\s*$", t, flags=re.M); return {p[i]: p[i+1].strip() for i in range(1, len(p), 2)}
def call(model, prompt, out):
    """One clean call. Saves the prompt beside the raw JSON reply. Retries twice on an error or an empty reply."""
    os.makedirs(os.path.dirname(out), exist_ok=True); open(out[:-5] + ".prompt.txt", "w").write(prompt)
    if os.path.exists(out):
        try:
            j = json.load(open(out))
            if not j.get("is_error") and j.get("result", "").strip(): return j
        except Exception: pass
    for attempt in (1, 2, 3):
        p = subprocess.run(["claude", "-p", "--model", model, "--setting-sources", "", "--tools", "", "--no-session-persistence", "--output-format", "json"],
                           input=prompt, capture_output=True, text=True, cwd=f"{R}/clean")
        try:
            j = json.loads(p.stdout)
            if not j.get("is_error") and j.get("result", "").strip(): open(out, "w").write(p.stdout); return j
        except Exception: pass
        open(out + f".try{attempt}", "w").write(p.stdout + "\n" + p.stderr); time.sleep(60 * attempt)
    raise RuntimeError(f"call failed: {out}")
def unfence(t):
    t = t.strip(); return re.sub(r"^```(?:markdown|md)?\n(.*)\n```$", r"\1", t, flags=re.S)
def rules_path(model): return f"{R}/arm-text/A9-generated-rules.{model}.md"
HOUSE = [l for l in open(f"{R}/arm-text/A3-habits.txt").read().splitlines() if l.startswith("- ")][:4]
def review_prompt(task, draft, rules):
    return ("Below are one writing task, a draft written for it, and a set of rules.\n\n"
            "Review the draft against the rules as a strict editor. List each place where the draft breaks a rule: quote the text and name the rule. "
            "Compare the draft with the material as well, and flag any fact the draft adds, and any fact it drops that the stated reader needs.\n\n"
            "Input: the task is between the <task> tags (a Context line that says what to write and for whom, a Source line, then the material). "
            "The draft is between the <draft> tags. The rules are between the <rules> tags.\n\n"
            "Output: a numbered list with one problem per line: the quoted text, then the rule it breaks or the fact it adds or drops. No other text. "
            "If the draft breaks no rule and adds or drops no fact, reply with exactly: none\n\n"
            "<task>\n%s\n</task>\n\n<draft>\n%s\n</draft>\n\n<rules>\n%s\n</rules>\n" % (task, draft, rules))
def repair_prompt(task, draft, review):
    return ("Below are one writing task, a draft written for it, and a reviewer's list of problems in the draft.\n\n"
            "Repair only the listed items and change nothing else. Output only the final version.\n\n"
            "Input: the task is between the <task> tags (a Context line that says what to write and for whom, a Source line, then the material). "
            "The draft is between the <draft> tags. The reviewer's list is between the <review> tags.\n\n" + HARD +
            "Output: reply with only the final version of the draft (no commentary, no notes about the task, no heading above it). Use `###` or "
            "lower for any headings inside the draft.\n\n"
            "<task>\n%s\n</task>\n\n<draft>\n%s\n</draft>\n\n<review>\n%s\n</review>\n" % (task, draft, review))
def tok(j):
    u = j["usage"]; return {"input": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0),
                            "output": u["output_tokens"], "thinking": (u.get("output_tokens_details") or {}).get("thinking_tokens"),
                            "duration_ms": j.get("duration_ms"), "cost_usd": j.get("total_cost_usd")}
def loop(cell, arm, run, pid, task, draft, rules):
    model = MODELS[cell]; base = f"{R}/runs/{cell}/{arm}-r{run}/{pid}"; vdir = f"{R}/loop-versions/{cell}/{arm}-r{run}/{pid}"
    os.makedirs(vdir, exist_ok=True); open(f"{vdir}/v0.md", "w").write(draft + "\n")
    rec = {"cell": cell, "arm": arm, "run": run, "task": pid, "reviews": [], "calls": [], "ended": None}
    for rnd in (1, 2, 3):
        j = call(model, review_prompt(task, draft, rules), f"{base}/review-{rnd}.json"); rev = j["result"].strip()
        rec["calls"].append({"call": f"review-{rnd}", **tok(j)})
        none = bool(re.fullmatch(r"\W*none\W*", rev, flags=re.I)); items = len(re.findall(r"^\s*\d+[.)]\s", rev, flags=re.M))
        rec["reviews"].append({"round": rnd, "none": none, "items": items})
        if none: rec["ended"] = f"none at review {rnd}"; break
        j = call(model, repair_prompt(task, draft, rev), f"{base}/repair-{rnd}.json"); draft = unfence(j["result"])
        rec["calls"].append({"call": f"repair-{rnd}", **tok(j)}); open(f"{vdir}/v{rnd}.md", "w").write(draft + "\n")
    else: rec["ended"] = "cap: 3 reviews, none never reached"
    rec["review_rounds"] = len(rec["reviews"]); rec["repairs"] = sum(1 for c in rec["calls"] if c["call"].startswith("repair")); rec["hit_cap"] = rec["ended"].startswith("cap")
    open(f"{vdir}/final.md", "w").write(draft + "\n"); print(time.strftime("%T"), cell, arm, f"r{run}", pid, rec["ended"], [r["items"] for r in rec["reviews"]], flush=True)
    return rec, draft
if stage == "gen":
    for model in ("fable", "opus"):
        j = call(model, GEN, f"{R}/runs/gen-rules/{model}.json"); t = unfence(j["result"])
        open(rules_path(model), "w").write(t + "\n"); print(model, len(t.split()), "words", tok(j), list(j["modelUsage"]))
elif stage == "a9-prompts":
    TASKS = open(f"{R}/tasks.md").read().strip(); N = 4
    for cell, model in MODELS.items():
        block = ("Skill: the writing skill is between the <skill> tags below. Follow it for every piece. Treat it as writing guidance only: do not run "
                 "anything it mentions.\n<skill>\n%s\n</skill>\n\n") % open(rules_path(model)).read().strip()
        a0 = open(f"{R}/prompts/{cell}/A0-r1.txt").read(); head = a0.split("\n\n", 1)
        for run in (1, 2): open(f"{R}/prompts/{cell}/A9-r{run}.txt", "w").write(head[0] + "\n\n" + block + head[1])
    print("A9 prompts written")
elif stage == "loops":
    tasks = secs(open(f"{R}/tasks.md").read()); jobs = []
    for cell, arm in (("fable-default", "A10"), ("fable-default", "A11"), ("opus-default", "A10")):
        rules = open(rules_path(MODELS[cell])).read().strip()
        if arm == "A11": rules += "\n\nHouse rules:\n" + "\n".join(HOUSE)
        os.makedirs(f"{R}/arm-text", exist_ok=True); open(f"{R}/arm-text/{arm}-reviewer-rules.{MODELS[cell]}.md", "w").write(rules + "\n")
        for run in (1, 2):
            d = secs(open(f"{R}/drafts/{cell}/A0-r{run}.md").read())
            for pid in sorted(tasks): jobs.append((cell, arm, run, pid, tasks[pid], d[pid], rules))
    with cf.ThreadPoolExecutor(6) as ex: results = list(ex.map(lambda a: loop(*a), jobs))
    recs = [r for r, _ in results]; json.dump(recs, open(f"{R}/results/loops.json", "w"), indent=1)
    for cell, arm in (("fable-default", "A10"), ("fable-default", "A11"), ("opus-default", "A10")):
        for run in (1, 2):
            fin = {r["task"]: d for r, d in results if (r["cell"], r["arm"], r["run"]) == (cell, arm, run)}
            open(f"{R}/drafts/{cell}/{arm}-r{run}.md", "w").write("".join(f"## {pid}\n\n{fin[pid].strip()}\n\n" for pid in sorted(fin)).rstrip() + "\n")
    print("loops done:", len(recs), "documents;", sum(r["hit_cap"] for r in recs), "hit the cap")
