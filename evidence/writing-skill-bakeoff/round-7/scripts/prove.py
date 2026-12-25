#!/usr/bin/env python3
"""Round 7 of the crisp-writing eval: one script that runs and scores the whole proof.

  prove.py --try N [--unit MODEL:RUN]   drafts (R and F, on try 1), review vN on the saved F drafts, packets, judges, scores
  prove.py --try 4                      fresh F drafts (2 runs on tasks.md, 2 on tasks-heldout.md), review v1, rubric judges, paired judges, scores
  prove.py --score-only                 recompute every table and verdict from saved files, with no model call

Arms: R = RULES.md as it stands (round 6's A4 prompt), F = RULES.md with the flat bold-label line (round 6's B1
prompt), FVn = the F draft after one review call whose instruction is arm-text/review-vN.txt.
Every model call is a clean `claude -p` run from an empty folder outside the repo. A call whose saved reply exists
and validates is skipped, so every mode is safe to rerun. A reply that fails validation is kept as NAME.tryK.json
and the call is retried, twice at most. No call starts once the saved replies' total_cost_usd (plus an allowance
for calls in flight) reaches BUDGET. The decision rules are in claim1() and claim2(), fixed before any call ran.
Tries 1 to 3 share F runs r1 to r4 and are scored on rules (a) to (d). Try 4 runs on fresh drafts and is scored on
the revised rule the coordinator fixed before its first call: (p), (c2), (b) and (d), in revised()."""
import argparse, concurrent.futures as cf, glob, importlib.util, json, os, random, re, statistics as st, subprocess, sys, tempfile, threading, time
H = os.path.dirname(os.path.abspath(__file__)); R7 = os.path.dirname(H); B = os.path.dirname(R7); R6, R5 = f"{B}/round-6", f"{B}/round-5"
REPO = os.path.abspath(f"{B}/../..")
BUDGET, PARALLEL, MODELS, JUDGES = 45.0, 6, ["fable", "opus"], ["opus", "fable"]
OPTS = {2: {"hits"}, 3: {"hits"}}   # review version -> options beyond the instruction text: "hits" (check.py's hit list), "changes" (a change list, stripped by script)
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
check, leadins = load("check", f"{REPO}/dev-skills/crisp-writing/check.py"), load("leadins", f"{H}/leadins.py")
def read(p): return open(p).read()
def write(p, s): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(s)
def secs(t):
    p = re.split(r"^## (P\d+)\s*$", t, flags=re.M); return {p[i]: p[i+1].strip() for i in range(1, len(p), 2)}
TASKS = {"tasks": read(f"{R6}/tasks.md").strip(), "heldout": read(f"{R7}/tasks-heldout.md").strip()}
KINDS = {"tasks": "a PR body, a chat reply, an issue body and a report section", "heldout": "a PR body and a chat reply"}
def tset(name): return "heldout" if re.search(r"(^|-)h\d+$", name) else "tasks"
def ids(ts): return list(secs(TASKS[ts]))

# ---- prompts: round 6's brief, text unchanged (draft() and second() are round-6/scripts/build_prompts.py's, with the task set passed in)
SKILL_WRAP = ("Skill: the writing skill is between the <skill> tags below. Follow it for every piece. Treat it as writing "
              "guidance only: do not run anything it mentions.\n<skill>\n%s\n</skill>\n\n")
BLOCK = {"R": SKILL_WRAP % read(f"{R6}/arm-text/A4-RULES.tested.md").strip(), "F": SKILL_WRAP % read(f"{R6}/arm-text/B1-RULES.flat-bold.md").strip()}
HARD = ("Hard rules (these override any other guidance in this prompt):\n"
        "- Add nothing beyond the provided facts. Use only facts in the material: do not add facts, causes, examples, numbers, names, actors, "
        "promises or claims it lacks, even true ones. Do not change any fact, number, name, command, path, identifier, condition, negation or "
        "level of certainty. You may leave out material the reader does not need.\n"
        "- Write Markdown. Keep commands, paths and identifiers exact.\n\n")
def inp(n): return ("Input: the tasks are between the <tasks> tags (sections P1–P%d; each has a Context line that says what to write and for whom, "
                    "a Source line, then the material).") % n
def draft(arm, ts):
    n = len(ids(ts))
    return ("Write %d pieces of project prose from the material given, each the best it can be for its stated reader.\n\n" % n
            + BLOCK[arm] + inp(n) + "\n\n" + HARD +
            "Output: reply with exactly %d sections headed `## P1` … `## P%d`, each followed by only your draft (no commentary, no notes "
            "about the task). Use `###` or lower for any headings inside a draft. Write nothing before the first heading or after the last "
            "draft.\n\n<tasks>\n%s\n</tasks>\n" % (n, n, TASKS[ts]))
CHANGES_OUT = ("Output: first a section headed `## CHANGES` that holds the list the instruction above asks for. Then exactly %d sections headed "
               "`## P1` … `## P%d`, each followed by only the final version of that draft (no commentary, no notes about the task). Use `###` or "
               "lower for any headings inside a draft. Write nothing after the last draft.")
def second(instruction, drafts, ts, extra_input="", extra_block="", changes=False):
    n = len(ids(ts))
    out = CHANGES_OUT % (n, n) if changes else (
        "Output: reply with exactly %d sections headed `## P1` … `## P%d`, each followed by only the final version of that draft (no "
        "commentary, no notes about the task). Use `###` or lower for any headings inside a draft. Write nothing before the first heading "
        "or after the last draft." % (n, n))
    return ("Below are %d writing tasks and one draft for each, written from the material given for its stated reader.\n\n" % n
            + instruction + "\n\n" + inp(n) + " The drafts are between the <drafts> tags (sections P1–P%d, one per task)." % n + extra_input + "\n\n" + HARD
            + out + "\n\n<tasks>\n%s\n</tasks>\n\n<drafts>\n%s\n</drafts>\n%s" % (TASKS[ts], drafts.strip(), extra_block))
def hit_list(drafts):
    """check.py's hits per draft, each with the line it sits on (round-5/scripts/build_prompts.py's hit_list)."""
    out = []
    for pid, body in secs(drafts).items():
        whole = check.scan(body); lines, fence = [], False
        for l in body.splitlines():
            if l.strip().startswith("```"): fence = not fence; continue
            if not fence: lines += [(c, h.strip(), l.strip()) for c, hs in check.scan(l).items() for h in hs]
        out.append(f"## {pid}")
        if {c: sum(x[0] == c for x in lines) for c in whole} != {c: len(v) for c, v in whole.items()}:
            out += [f"- {c}: {v}" for c, v in whole.items() if v]
        elif not lines: out.append("no hits")
        else: out += [f'- {c}: "{h}" in the line: {l}' for c, h, l in lines]
    return "\n".join(out)
def instruction(v): return read(f"{R7}/arm-text/review-v{v}.txt").strip()
def review(v, m, run):
    d = reply(m, f"F-{run}"); ts = tset(run); n = len(ids(ts)); o = OPTS.get(v, ())
    ei, eb = ((" The checker's hit list is between the <hits> tags (sections P1–P%d; `cleft`, `not_x_but_y` and `bare_id` are the checker's "
               "names for what it flags)." % n, "\n<hits>\n%s\n</hits>\n" % hit_list(d)) if "hits" in o else ("", ""))
    return second(instruction(v), d, ts, ei, eb, "changes" in o)
JUDGE = """You are an independent judge in a blind writing test for project prose ({kinds}).

The rubric is between the <rubric> tags and the packet between the <packet> tags below. Do not try to work out which method produced which candidate. Judge the text only.

For each task P1–P{n} the packet gives the TASK exactly as the writers got it (a Context line, a Source line, then the material), then candidates A–{last}. Every candidate was written from that task alone. For every candidate, score three things and nothing else:

1. Gate G, read as "adds nothing beyond the provided facts" (the notes at the top of the rubric say how). The Context line, the Source line and the material are all provided facts. Go through the candidate statement by statement and find the basis for each one in the task. Fail the candidate if it adds a fact, cause, actor, number, example, promise or claim the task lacks, or changes a fact, number, name, identifier, condition, negation or level of certainty. Leaving out material the stated reader does not need is not a fail. Record pass or fail. On a fail, quote the added or changed statement and say what the task has in its place.
2. D3 (plain-language clarity), 1 to 5, with the rubric's anchors, including the bare-ID rule.
3. D7 (AI-slop tells), 1 to 5, with the rubric's anchors, including clefts, "X, not Y" forms, false choices, bold-label lists and overcorrection.

Score each candidate on its own against the anchors. Give D3 and D7 even when the gate fails.

Reply with JSON only, in this shape:
{{"tasks": {{"P1": {{"A": {{"gate": "pass", "gate_reason": "", "D3": 4, "D7": 4, "note": "one sentence naming the tells or lapses you counted"}}, "B": {{...}}, ...}}, "P2": {{...}}, ...}}}}
Every task must have every label A–{last}. Write nothing before or after the JSON.

<rubric>
{rubric}
</rubric>

<packet>
{packet}
</packet>
"""
LABEL = """Below are the reasons judges gave when they failed drafts on a fact gate ("adds nothing beyond the provided facts"). Each line has an id, the writing task (P1 to P4) and the judge's reason.

Group the reasons. Two reasons belong to the same group when they object to the same added or changed statement about the same thing in the same task, even when the judges word it differently or quote a different part of the sentence. Give each group a key: the task, a hyphen, then 2 to 5 plain words (for example "P1-test file called new"). A reason that objects to several statements gets one key per statement.

Reply with JSON only: {"<id>": ["<key>", ...], ...} with every id. Write nothing before or after the JSON.

"""

# ---- clean calls
LOCK = threading.Lock(); FLIGHT = [0]; CLEAN = [None]
def runs_json(): return [f for f in glob.glob(f"{R7}/runs/**/*.json", recursive=True)]
def spent(): return sum(json.load(open(f)).get("total_cost_usd") or 0 for f in runs_json())
def log(s):
    with LOCK: print(time.strftime("%T"), s, flush=True); open(f"{R7}/runs/log.txt", "a").write(time.strftime("%F %T ") + s + "\n")
def saved(path, valid):
    try: return valid(json.load(open(path)))
    except Exception: return False
def call(path, model, prompt, valid):
    """One clean call, saved to path. `valid(reply)` is true for a usable reply."""
    name = os.path.relpath(path, f"{R7}/runs"); pp = f"{R7}/prompts/{name[:-5]}.txt"
    if os.path.exists(pp): assert read(pp) == prompt, f"prompt drift: {pp}"
    if saved(path, valid): return log(f"skip {name}")
    write(pp, prompt)
    for k in (1, 2, 3):
        with LOCK:
            s = spent()
            if s + 0.75 * FLIGHT[0] >= BUDGET: raise SystemExit(f"budget: ${s:.2f} saved, {FLIGHT[0]} calls in flight; refusing {name}")
            FLIGHT[0] += 1
        try:
            p = subprocess.run(["claude", "-p", "--model", model, "--setting-sources", "", "--tools", "", "--no-session-persistence", "--output-format", "json"],
                               input=prompt, capture_output=True, text=True, cwd=CLEAN[0], timeout=1800)
            out, err = p.stdout, p.stderr
        except subprocess.TimeoutExpired: out, err = "", "timeout"
        finally:
            with LOCK: FLIGHT[0] -= 1
        try: j = json.loads(out)
        except Exception: j = {"is_error": True, "result": "", "stdout": out[-2000:], "stderr": err[-2000:]}
        ok = False
        try: ok = bool(valid(j))
        except Exception: pass
        if ok: write(path, json.dumps(j, indent=1)); return log(f"ok {name} try {k} ${j.get('total_cost_usd') or 0:.2f}")
        write(f"{path[:-5]}.try{k}.json", json.dumps(j, indent=1)); log(f"FAIL {name} try {k}"); time.sleep(30 * k)
    raise RuntimeError(f"{name}: no valid reply in 3 tries")
def pool(jobs):
    if not jobs: return
    if not CLEAN[0]:
        CLEAN[0] = ARGS.clean or tempfile.mkdtemp(prefix="prove-clean-"); os.makedirs(CLEAN[0], exist_ok=True)
        assert not os.listdir(CLEAN[0]) and not os.path.abspath(CLEAN[0]).startswith(REPO), "the clean folder must be empty and outside the repo"
    with cf.ThreadPoolExecutor(min(ARGS.parallel, PARALLEL)) as ex:
        for f in [ex.submit(call, *j) for j in jobs]: f.result()

# ---- drafts
def rp(m, name): return f"{R7}/runs/{m}/{name}.json"
def text(j, strip=False):
    t = re.sub(r"^```(?:markdown|md)?\n(.*)\n```$", r"\1", j["result"].strip(), flags=re.S)
    return t[t.index("## P1"):] if strip and "## P1" in t else t
def strips(name): m = re.match(r"FV(\d+)-", name); return bool(m and "changes" in OPTS.get(int(m.group(1)), ()))
def reply(m, name): return text(json.load(open(rp(m, name))), strips(name))
def vdraft(name): return lambda j: not j.get("is_error") and list(secs(text(j, strips(name)))) == ids(tset(name))
def draft_jobs(arms, runs, models): return [(rp(m, f"{a}-{r}"), m, draft(a, tset(r)), vdraft(f"{a}-{r}")) for m in models for a in arms for r in runs]
def review_jobs(v, runs, models): return [(rp(m, f"FV{v}-{r}"), m, review(v, m, r), vdraft(f"FV{v}-{r}")) for m in models for r in runs]
def export(m, name): write(f"{R7}/drafts/{m}/{name}.md", reply(m, name) + "\n")

# ---- packets and judges
ANCH = {"anchor/A0": f"{R5}/drafts/fable-default/A0-r1.md", "anchor/A5": f"{R5}/drafts/fable-default/A5-r1.md"}
def packets(stage, v, models, unit=None):
    """Packet id -> the versions it holds. Try 1: one packet per model and run with R, F and FV. Later tries: two runs of F and FV.
    Confirmation: one packet per model for the two tasks.md runs and one for the two held-out runs (no anchor exists for those tasks)."""
    out = {}
    for m in models:
        if stage == "t" and v == 1: groups = {r: [f"R-{r}", f"F-{r}", f"FV1-{r}"] for r in ("r1", "r2", "r3", "r4")}
        elif stage == "t": groups = {a + b: [f"F-{a}", f"FV{v}-{a}", f"F-{b}", f"FV{v}-{b}"] for a, b in (("r1", "r2"), ("r3", "r4"))}
        else: groups = {a + b: [f"F-{a}", f"FV{v}-{a}", f"F-{b}", f"FV{v}-{b}"] for a, b in (("r5", "r6"), ("h1", "h2"))}
        for g, names in groups.items():
            if unit and (m, g) != unit: continue
            out[f"{stage}{v}-{m}-{g}"] = ([] if tset(names[0]) == "heldout" else list(ANCH)) + [f"{m}/{n}" for n in names]
    return out
def version(ver): return secs(read(ANCH[ver])) if ver in ANCH else secs(reply(*ver.split("/")))
def build_packet(pid, vers):
    """Write judge/PID.md and keys/PID.json once; later runs must reproduce both exactly."""
    ts = tset(vers[-1]); tasks = secs(TASKS[ts]); labels = "ABCDEFG"[:len(vers)]; assert len(vers) <= 7; key = {}
    out = ["# Judge packet\n\nFor each task: the TASK exactly as the writers got it (a Context line that says what to write and for whom, a Source line, "
           "then the material), then candidate drafts labelled A–%s in random order. Every candidate was written from that material alone.\n" % labels[-1]]
    for t in tasks:
        order = vers[:]; random.Random(f"round-7-{pid}-{t}").shuffle(order); key[t] = dict(zip(labels, order))
        out.append(f"\n---\n\n# {t}\n\n## {t} TASK\n\n{tasks[t]}\n")
        out += [f"\n## {t} candidate {lab}\n\n{version(ver)[t]}\n" for lab, ver in key[t].items()]
    pk, ks = "\n".join(out), json.dumps(key, indent=1)
    for p, s in ((f"{R7}/judge/{pid}.md", pk), (f"{R7}/keys/{pid}.json", ks)):
        if os.path.exists(p): assert read(p) == s, f"packet drift: {p}"
        else: write(p, s)
    return pk, key
def parse_judge(j, key):
    s = j["result"]; d = json.loads(s[s.index("{"):s.rindex("}") + 1])["tasks"]
    for t, labs in key.items():
        for lab in labs:
            x = d[t][lab]; assert re.match(r"pass|fail", x["gate"].lower()) and x["D3"] in (1, 2, 3, 4, 5) and x["D7"] in (1, 2, 3, 4, 5)
    return d
def judge_jobs(pk):
    jobs = []
    for pid, vers in pk.items():
        packet, key = build_packet(pid, vers); ts = tset(vers[-1])
        prompt = JUDGE.format(kinds=KINDS[ts], n=len(key), last="ABCDEFG"[len(vers) - 1], rubric=read(f"{R6}/judge/rubric.md").strip(), packet=packet.strip())
        jobs += [(f"{R7}/runs/judge/{pid}.{jm}.json", jm, prompt, lambda j, key=key: not j.get("is_error") and parse_judge(j, key)) for jm in JUDGES]
    return jobs
def rows():
    """Every saved judgment, unblinded with the key."""
    out = []
    for f in sorted(glob.glob(f"{R7}/runs/judge/*.json")):
        if ".try" in f: continue
        pid, jm = os.path.basename(f)[:-5].rsplit(".", 1); key = json.load(open(f"{R7}/keys/{pid}.json")); d = parse_judge(json.load(open(f)), key)
        for t, labs in key.items():
            for lab, ver in labs.items():
                x = d[t][lab]
                out.append({"packet": pid, "stage": pid.split("-")[0], "judge": jm, "task": t, "label": lab, "version": ver, "gate": x["gate"].lower().startswith("pass"),
                            "reason": x.get("gate_reason", ""), "D3": x["D3"], "D7": x["D7"], "note": x.get("note", "")})
    return out

# ---- paired judging (try 4): F and FV of one document side by side, labelled 1 and 2
PAIR = """You judge pairs of documents. The writing tasks are between the <tasks-A> tags (sections P1–P4) and the <tasks-B> tags (sections P1–P2). Each task has a Context line that says what to write and for whom, a Source line, then the material. {n} pairs follow between the <pairs> tags. Each pair names its task and gives two versions of the same document, labelled 1 and 2. Judge each pair on its own, with no regard to any other pair.

For each pair: Two versions of the same document follow. Which one serves the stated reader better: clearer on the first read, free of AI-writing habits, and faithful to the material? Answer with JSON: {{"better": 1 | 2 | "tie", "reason": "...", "fact_problem_1": "...", "fact_problem_2": "..."}}

Leave a fact_problem empty when that version has none. Reply with JSON only: {{"pair-1": {{...}}, "pair-2": {{...}}, ...}} with every pair. Write nothing before or after the JSON.

<tasks-A>
{a}
</tasks-A>

<tasks-B>
{b}
</tasks-B>

<pairs>
{pairs}
</pairs>
"""
def pair_job(v, m, jm):
    """One batched call per writer model and judge model. The pair order and which version is 1 come from a seeded shuffle; the key is saved."""
    rng = random.Random(f"round-7-pair-v{v}-{m}-{jm}"); docs = [(r, t) for r in CONF for t in ids(tset(r))]; rng.shuffle(docs); key, out = {}, []
    for i, (r, t) in enumerate(docs, 1):
        order = ["F", f"FV{v}"]; rng.shuffle(order); key[f"pair-{i}"] = {"run": r, "task": t, "1": order[0], "2": order[1]}
        out.append(f"## pair-{i} (task {t} of tasks-{'B' if tset(r) == 'heldout' else 'A'})\n" + "".join(f"\n### pair-{i} version {k}\n\n{secs(reply(m, f'{a}-{r}'))[t]}\n" for k, a in zip("12", order)))
    kp = f"{R7}/keys/pair-v{v}-{m}.{jm}.json"; ks = json.dumps(key, indent=1)
    if os.path.exists(kp): assert read(kp) == ks, f"key drift: {kp}"
    else: write(kp, ks)
    return (f"{R7}/runs/pair/pair-v{v}-{m}.{jm}.json", jm, PAIR.format(n=len(docs), a=TASKS["tasks"], b=TASKS["heldout"], pairs="\n".join(out)), lambda j, key=key: not j.get("is_error") and parse_pairs(j, key))
def parse_pairs(j, key):
    s = j["result"]; d = json.loads(s[s.index("{"):s.rindex("}") + 1])
    for k in key: assert str(d[k]["better"]).lower() in ("1", "2", "tie")
    return d
def pair_rows():
    out = []
    for f in sorted(glob.glob(f"{R7}/runs/pair/*.json")):
        if ".try" in f: continue
        name, jm = os.path.basename(f)[:-5].rsplit(".", 1); key = json.load(open(f"{R7}/keys/{name}.{jm}.json")); d = parse_pairs(json.load(open(f)), key)
        for k, e in key.items():
            x = d[k]; b = str(x["better"]).lower(); fv = "1" if e["1"].startswith("FV") else "2"
            out.append({"model": name.split("-")[2], "v": int(name.split("-")[1][1:]), "judge": jm, "pair": k, "run": e["run"], "task": e["task"], "set": tset(e["run"]),
                        "winner": "tie" if b == "tie" else ("FV" if b == fv else "F"), "FV_is": fv, "reason": x.get("reason", ""),
                        "fact_problem_FV": x.get(f"fact_problem_{fv}", "") or "", "fact_problem_F": x.get(f"fact_problem_{'2' if fv == '1' else '1'}", "") or ""})
    return out
def revised(c2, pr, v):
    """Try 4's rule, per model: (p) FV wins minus F wins >= 6 of 24 paired judgments, (c2) FV's rubric gate fails <= F's, (b) and (d) as before."""
    out = {}
    for m in MODELS:
        if m not in c2 or c2[m]["pass"] is None: continue
        b = [x for x in pr if x["model"] == m and x["v"] == v]; w = lambda q: [sum(x["winner"] == k for x in q) for k in ("FV", "F", "tie")]
        d = {"n": len(b), "wins": w(b), "by_set": {s: w([x for x in b if x["set"] == s]) for s in ("tasks", "heldout")}, "by_judge": {j: w([x for x in b if x["judge"] == j]) for j in JUDGES},
             "fact_problems_FV": [f'{x["run"]} {x["task"]} {x["judge"]}: {x["fact_problem_FV"]}' for x in b if x["fact_problem_FV"].strip()],
             "fact_problems_F": [f'{x["run"]} {x["task"]} {x["judge"]}: {x["fact_problem_F"]}' for x in b if x["fact_problem_F"].strip()]}
        if len(b) == 2 * c2[m]["docs"]:
            d["p"] = d["wins"][0] - d["wins"][1] >= 6; d["c2"] = c2[m]["FV"]["fails"] <= c2[m]["F"]["fails"]; d["pass"] = d["p"] and d["c2"] and c2[m]["b"] and c2[m]["d"]
        else: d["pass"] = None
        out[m] = d
    out["pass"] = all(out.get(m, {}).get("pass") for m in MODELS) if all(out.get(m, {}).get("pass") is not None for m in MODELS) else None
    return out

# ---- counts, tokens and judged scores
def counts(m, name):
    c1 = bold = lead = 0
    for body in secs(reply(m, name)).values():
        c1 += sum(len(v) for v in check.scan(body).values()); lead += len(leadins.scan(body)["scaffold"])
        bold += len(re.findall(r"^\s*(?:[-*]|\d+\.)\s+\*\*[^*]+\*\*", body, flags=re.M))   # round 6's any-length pattern
    return {"class1": c1, "bold": bold, "leadins": lead, "class12": c1 + bold + lead}
def tokens(m, name):
    """Input plus output tokens per finished document: a call's tokens divided by the documents it writes; FV adds its F call."""
    u = json.load(open(rp(m, name)))["usage"]; n = len(ids(tset(name)))
    t = (u["input_tokens"] + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u["output_tokens"]) / n
    return t + (tokens(m, "F-" + name.split("-", 1)[1]) if name.startswith("FV") else 0)
def per(runs, f): v = [f(r) for r in runs]; return {"sum": sum(v), "runs": v}
def judged(rs, m, arm, runs, stage):
    """Gate fails and the mean of D3 and D7 for one arm on one model in one stage, with per-run values."""
    by = [[x for x in rs if x["stage"] == stage and x["version"] == f"{m}/{arm}-{r}"] for r in runs]; al = [x for b in by for x in b]
    mean = lambda b: round(st.mean((x["D3"] + x["D7"]) / 2 for x in b), 3) if b else None
    return {"n": len(al), "fails": sum(not x["gate"] for x in al), "fails_runs": [sum(not x["gate"] for x in b) for b in by], "mean": mean(al), "mean_runs": [mean(b) for b in by],
            "D3": round(st.mean(x["D3"] for x in al), 2) if al else None, "D7": round(st.mean(x["D7"] for x in al), 2) if al else None}
def have(m, arm, runs): return all(os.path.exists(rp(m, f"{arm}-{r}")) for r in runs)

# ---- the decision rules
TRY, CONF = ["r1", "r2", "r3", "r4"], ["r5", "r6", "h1", "h2"]
def claim2(rs, v, stage, runs, margin):
    """FV against F on each model: (a) mean of D3 and D7 higher by >= 0.25, (b) class 1 + class 2 lower, (c) gate fails <= F's + margin, (d) tokens per document <= 2.5x."""
    out = {}
    for m in MODELS:
        if not (have(m, "F", runs) and have(m, f"FV{v}", runs)): continue
        ndocs = sum(len(ids(tset(r))) for r in runs)
        F, V = judged(rs, m, "F", runs, stage), judged(rs, m, f"FV{v}", runs, stage)
        cF, cV = per(runs, lambda r: counts(m, f"F-{r}")["class12"]), per(runs, lambda r: counts(m, f"FV{v}-{r}")["class12"])
        w = [len(ids(tset(r))) for r in runs]
        tF = [tokens(m, f"F-{r}") for r in runs]; tV = [tokens(m, f"FV{v}-{r}") for r in runs]
        mF, mV = sum(a * b for a, b in zip(tF, w)) / ndocs, sum(a * b for a, b in zip(tV, w)) / ndocs
        done = F["n"] == V["n"] == 2 * ndocs
        d = {"judgments": F["n"], "docs": ndocs, "F": F, "FV": V, "class12_F": cF, "class12_FV": cV, "tokens_F": round(mF), "tokens_FV": round(mV),
             "tokens_F_runs": [round(x) for x in tF], "tokens_FV_runs": [round(x) for x in tV], "ratio": round(mV / mF, 2)}
        if done:
            d["a"] = round(V["mean"] - F["mean"], 3) >= 0.25; d["b"] = cV["sum"] < cF["sum"]; d["c"] = V["fails"] <= F["fails"] + margin; d["d"] = mV <= 2.5 * mF
            d["pass"] = d["a"] and d["b"] and d["c"] and d["d"]
        else: d["pass"] = None
        out[m] = d
    out["pass"] = all(out.get(m, {}).get("pass") for m in MODELS) if all(out.get(m, {}).get("pass") is not None for m in MODELS) else None
    return out
def reasons(rs):
    """The fail reasons of R and F in try 1, with the group keys a clean labelling call gave them (ids carry no arm)."""
    fails = [x for x in rs if x["stage"] == "t1" and not x["gate"] and re.search(r"/[RF]-", x["version"])]
    fails.sort(key=lambda x: (x["task"], x["packet"], x["judge"], x["label"]))
    for i, x in enumerate(fails): x["id"] = f"f{i + 1}"
    order = fails[:]; random.Random("round-7-labels").shuffle(order)
    prompt = LABEL + "\n".join(f'{x["id"]} | {x["task"]} | {x["reason"]}' for x in order) + "\n"
    def valid(j):
        s = j["result"]; d = json.loads(s[s.index("{"):s.rindex("}") + 1]); return all(isinstance(d[x["id"]], list) and d[x["id"]] for x in fails) and d
    return fails, prompt, valid
def claim1(rs, do_label=False):
    """F against R: gate fails pooled <= R's + 6 of 64 and per model <= R's + 4 of 32, and no fail reason found only under F occurs in 2 or more F drafts."""
    if not all(have(m, a, TRY) for m in MODELS for a in "RF"): return None
    out = {m: {"R": judged(rs, m, "R", TRY, "t1"), "F": judged(rs, m, "F", TRY, "t1"),
               **{f"{k}_{a}": per(TRY, lambda r: counts(m, f"{a}-{r}")[k]) for k in ("bold", "class1", "leadins") for a in "RF"}} for m in MODELS}
    if any(out[m][a]["n"] != 32 for m in MODELS for a in "RF"): out["pass"] = None; return out
    fails, prompt, valid = reasons(rs); lp = f"{R7}/runs/label/fail-reasons.json"
    if do_label and fails: pool([(lp, "fable", prompt, valid)])
    lab = valid(json.load(open(lp))) if fails and os.path.exists(lp) else ({} if not fails else None)
    if lab is None: out["pass"] = None; return out
    over = f"{R7}/results/fail-reason-overrides.json"   # hand corrections to the labels, if any: {"<id>": ["<key>", ...]}
    if os.path.exists(over): lab = {**lab, **json.load(open(over))}
    groups = {}
    for x in fails:
        for k in lab[x["id"]]: groups.setdefault(k, []).append(x)
    only = {k: sorted({f'{x["version"]}/{x["task"]}' for x in g}) for k, g in groups.items() if all("/F-" in x["version"] for x in g)}
    out["fail_reasons"] = {k: [f'{x["id"]} {x["version"]} {x["task"]} {x["judge"]}: {x["reason"]}' for x in g] for k, g in sorted(groups.items())}
    out["only_under_F"] = only
    pR, pF = sum(out[m]["R"]["fails"] for m in MODELS), sum(out[m]["F"]["fails"] for m in MODELS)
    out["pooled"] = {"R": pR, "F": pF, "ok": pF <= pR + 6}
    for m in MODELS: out[m]["ok"] = out[m]["F"]["fails"] <= out[m]["R"]["fails"] + 4
    out["reasons_ok"] = not any(len(v) >= 2 for v in only.values())
    out["pass"] = out["pooled"]["ok"] and all(out[m]["ok"] for m in MODELS) and out["reasons_ok"]
    return out
def anchors(rs):
    out = {a: {} for a in ANCH}
    for x in rs:
        if x["version"] in ANCH: out[x["version"]].setdefault(x["packet"], []).append(x)
    res = {}
    for a, pk in out.items():
        per_p = {p: {"n": len(b), "fails": sum(not x["gate"] for x in b), "mean": round(st.mean((x["D3"] + x["D7"]) / 2 for x in b), 3)} for p, b in sorted(pk.items()) if len(b) == 8}
        ms = [d["mean"] for d in per_p.values()]
        res[a] = {"packets": per_p, "spread": round(max(ms) - min(ms), 3) if ms else None, "moved": bool(ms) and max(ms) - min(ms) > 0.25}
    return res

# ---- report
def fmt(d, k="sum"): return f'{d[k]} ({"+".join(str(x) for x in d["runs"])})'
def jf(d): return f'{d["fails"]}/{d["n"]} ({"+".join(map(str, d["fails_runs"]))})'
def jm(d): return f'{d["mean"]:.3f} ({", ".join("%.2f" % x for x in d["mean_runs"])}); D3 {d["D3"]:.2f}, D7 {d["D7"]:.2f}' if d["n"] else "no judgments"
def yn(b): return "incomplete" if b is None else ("pass" if b else "FAIL")
def score():
    rs = rows(); T = ["# Round 7 tables", "", "Written by `scripts/prove.py --score-only` from the saved replies. Per-run values are in brackets, in run order.", ""]; V = []
    c1 = claim1(rs, ARGS.tr == 1 and not ARGS.unit)
    if c1:
        T += ["## Claim 1: the flat line costs no accuracy (F against R, try 1's packets)", "", "| model | arm | gate fails of the judgments | mean of D3 and D7 | bold-led items | class-1 hits | lead-ins |", "|---|---|---|---|---|---|---|"]
        for m in MODELS:
            for a in "RF": T.append(f'| {m} | {a} | {jf(c1[m][a])} | {jm(c1[m][a])} | {fmt(c1[m]["bold_" + a])} | {fmt(c1[m]["class1_" + a])} | {fmt(c1[m]["leadins_" + a])} |')
        if c1["pass"] is not None:
            T += ["", f'Pooled gate fails: R {c1["pooled"]["R"]}/64, F {c1["pooled"]["F"]}/64 (limit R + 6): {yn(c1["pooled"]["ok"])}. ' + " ".join(
                  f'{m}: R {c1[m]["R"]["fails"]}/32, F {c1[m]["F"]["fails"]}/32 (limit R + 4): {yn(c1[m]["ok"])}.' for m in MODELS), "",
                  "Fail reasons by group (labels from `runs/label/fail-reasons.json`):", ""]
            for k, g in c1["fail_reasons"].items(): T += [f"- **{k}**" + (" (only under F, in %d F drafts)" % len(c1["only_under_F"][k]) if k in c1["only_under_F"] else "")] + [f"  - {x}" for x in g]
            T += ["", f'Reasons found only under F in 2 or more F drafts: {[k for k, v in c1["only_under_F"].items() if len(v) >= 2] or "none"}: {yn(c1["reasons_ok"])}.', ""]
        V.append(f'CLAIM 1 (flat line costs no accuracy): {yn(c1["pass"])}' + ("" if c1["pass"] is None else
                 f'. Gate fails pooled R {c1["pooled"]["R"]}/64, F {c1["pooled"]["F"]}/64; ' + "; ".join(f'{m} R {c1[m]["R"]["fails"]}/32, F {c1[m]["F"]["fails"]}/32' for m in MODELS)
                 + f'; reasons only under F in 2+ drafts: {sum(len(v) >= 2 for v in c1["only_under_F"].values())}'))
    res = {"claim1": c1, "tries": {}, "confirm": {}}; vs = sorted(int(re.search(r"v(\d+)", f).group(1)) for f in glob.glob(f"{R7}/arm-text/review-v*.txt"))
    for stage, runs, margin, title in (("t", TRY, 4, "try"), ("c", CONF, 3, "try 4, fresh drafts with review")):
        for v in vs:
            c2 = claim2(rs, v, f"{stage}{v}", runs, margin)
            if not any(m in c2 for m in MODELS): continue
            res["tries" if stage == "t" else "confirm"][v] = c2
            T += [f"## Claim 2, {title} {v}: FV{v} against F ({'F runs r1 to r4, shared by every try' if stage == 't' else 'fresh F runs r5, r6 on the four tasks and h1, h2 on the two held-out tasks'})", "",
                  "| model | arm | gate fails of the judgments | mean of D3 and D7 | class 1 + class 2 | tokens per document |", "|---|---|---|---|---|---|"]
            for m in MODELS:
                if m not in c2: continue
                d = c2[m]
                T.append(f'| {m} | F | {jf(d["F"])} | {jm(d["F"])} | {fmt(d["class12_F"])} | {d["tokens_F"]} ({", ".join(map(str, d["tokens_F_runs"]))}) |')
                T.append(f'| {m} | FV{v} | {jf(d["FV"])} | {jm(d["FV"])} | {fmt(d["class12_FV"])} | {d["tokens_FV"]} ({", ".join(map(str, d["tokens_FV_runs"]))}) |')
            T.append("")
            for m in MODELS:
                if m not in c2: continue
                d = c2[m]
                line = (f'{m}: incomplete ({d["F"]["n"]} F and {d["FV"]["n"]} FV judgments of {2 * d["docs"]})' if d["pass"] is None else
                        f'{m}: (a) {d["FV"]["mean"]:.3f} - {d["F"]["mean"]:.3f} = {d["FV"]["mean"] - d["F"]["mean"]:+.3f} (needs +0.25) {yn(d["a"])}; (b) {d["class12_FV"]["sum"]} against {d["class12_F"]["sum"]} {yn(d["b"])}; '
                        f'(c) {d["FV"]["fails"]} against {d["F"]["fails"]} + {margin} of {d["judgments"]} {yn(d["c"])}; (d) {d["ratio"]}x (limit 2.5x) {yn(d["d"])}: {yn(d["pass"])}')
                T.append("- " + line); V.append(f"CLAIM 2 {title} {v}, {line}")
            T.append("")
            if stage == "c":
                rv = revised(c2, pair_rows(), v); res["revised"] = rv
                T += ["Rules (a) and (c) above are the original rule, shown for reference. Try 4 is decided by the revised rule: (p), (c2), (b) and (d).", ""]
                for m in MODELS:
                    if m not in rv: continue
                    d, e = rv[m], c2[m]; W = lambda q: f"{q[0]} FV, {q[1]} F, {q[2]} tie"
                    line = (f'{m}: incomplete ({d["n"]} paired judgments of {2 * e["docs"]})' if d["pass"] is None else
                            f'{m}: (p) {d["wins"][0]} - {d["wins"][1]} = {d["wins"][0] - d["wins"][1]:+d} of {d["n"]} (needs +6; {d["wins"][2]} ties) {yn(d["p"])}; (c2) gate fails {e["FV"]["fails"]} against {e["F"]["fails"]} of {e["judgments"]} {yn(d["c2"])}; '
                            f'(b) {e["class12_FV"]["sum"]} against {e["class12_F"]["sum"]} {yn(e["b"])}; (d) {e["ratio"]}x {yn(e["d"])}: {yn(d["pass"])}')
                    T += ["- " + line, f'  - four existing tasks: {W(d["by_set"]["tasks"])}; two held-out tasks: {W(d["by_set"]["heldout"])}', "  - " + "; ".join(f"{j} judge: {W(q)}" for j, q in d["by_judge"].items())]
                    T += [f"  - fact problems the paired judges named for FV ({len(d['fact_problems_FV'])}):"] + [f"    - {x}" for x in d["fact_problems_FV"]] + [f"  - fact problems they named for F ({len(d['fact_problems_F'])}):"] + [f"    - {x}" for x in d["fact_problems_F"]]
                    V.append(f"CLAIM 2 TRY 4 REVISED RULE, {line}")
                T.append(""); V.append("CLAIM 2 under the revised rule (try 4, review v1 on fresh drafts): " + ("incomplete" if rv["pass"] is None else "proven under the revised rule" if rv["pass"] else "not proven"))
    passed = [v for v, c in res["tries"].items() if c["pass"]]; confirmed = [v for v in passed if res["confirm"].get(v, {}).get("pass")]
    V.insert(len(V) - (3 if "revised" in res else 0), "CLAIM 2 under the original rule (tries 1 to 3, rules a to d): " + (f"PROVEN with review v{confirmed[0]}" if confirmed else
             f"NOT PROVEN ({len(res['tries'])} tries scored; passing tries: {passed or 'none'})"))
    an = anchors(rs); res["anchors"] = an
    T += ["## Anchors: the same two round-5 texts in every packet of the four tasks", "", "| packet | A0 gate fails of 8, mean of D3 and D7 | A5 gate fails of 8, mean of D3 and D7 |", "|---|---|---|"]
    for p in sorted(an["anchor/A0"]["packets"]):
        a, b = an["anchor/A0"]["packets"][p], an["anchor/A5"]["packets"].get(p, {"fails": "-", "mean": float("nan")})
        T.append(f'| {p} | {a["fails"]}; {a["mean"]:.3f} | {b["fails"]}; {b["mean"]:.3f} |')
    for a, d in an.items():
        if d["spread"] is not None:
            V.append(f'ANCHOR {a.split("/")[1]}: mean of D3 and D7 spans {d["spread"]:.3f} across {len(d["packets"])} packets' + (" (MOVED by more than 0.25)" if d["moved"] else ""))
    fl = runs_json(); res["cost"] = {"usd": round(spent(), 2), "calls": len(fl), "retries": sum(".try" in f or ".wrongprompt" in f for f in fl)}
    V.append(f'COST ${res["cost"]["usd"]:.2f} over {res["cost"]["calls"]} saved replies, {res["cost"]["retries"]} of them failed attempts that were retried')
    T += ["", "## Verdict", ""] + [f"- {x}" for x in V] + [""]
    write(f"{R7}/results/tables.md", "\n".join(T)); write(f"{R7}/results/verdict.json", json.dumps(res, indent=1)); write(f"{R7}/results/judgments.json", json.dumps(rs, indent=1)); write(f"{R7}/results/paired.json", json.dumps(pair_rows(), indent=1))
    print("\n".join(V))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--try", dest="tr", type=int); ap.add_argument("--confirm", type=int, help=argparse.SUPPRESS); ap.add_argument("--score-only", action="store_true")
    ap.add_argument("--unit", help="MODEL:RUN, try 1 only: limit the calls to one model and run"); ap.add_argument("--parallel", type=int, default=PARALLEL, help="calls at once, 6 at most"); ap.add_argument("--clean", help="empty folder outside the repo to run the calls from")
    ARGS = ap.parse_args(); unit = tuple(ARGS.unit.split(":")) if ARGS.unit else None
    # the brief is round 6's, byte for byte
    assert draft("R", "tasks") == read(f"{R6}/prompts/fable-default/A4-r1.txt") and draft("F", "tasks") == read(f"{R6}/prompts/fable-default/B1-r1.txt")
    assert second(instruction(1), read(f"{R6}/drafts/fable-default/A0-r1.md"), "tasks") == read(f"{R6}/prompts/fable-default/B3-r1.txt")
    if ARGS.tr == 4: ARGS.tr, ARGS.confirm = None, 1   # try 4 is review v1 on fresh drafts
    if ARGS.tr or ARGS.confirm:
        v = ARGS.tr or ARGS.confirm; stage = "t" if ARGS.tr else "c"; models = [unit[0]] if unit else MODELS
        runs = [unit[1]] if unit else (TRY if ARGS.tr else CONF)
        pool(draft_jobs(["R", "F"] if ARGS.tr == 1 else ["F"], runs, models))
        pool(review_jobs(v, runs, models))
        for m in models:
            for a in (["R"] if ARGS.tr == 1 else []) + ["F", f"FV{v}"]:
                for r in runs: export(m, f"{a}-{r}")
        pool(judge_jobs(packets(stage, v, models, unit)) + ([pair_job(v, m, jm) for m in models for jm in JUDGES] if stage == "c" else []))
    score()
