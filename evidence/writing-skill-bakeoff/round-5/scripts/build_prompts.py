"""Build the exact prompt for each clean `claude -p` call of round 5.
Usage: build_prompts.py ROUND_DIR stage1            first drafts for A0-A5 in every cell
       build_prompts.py ROUND_DIR stage2 CHECK_PY   second calls for A6, A7 (on the A0 draft) and A8 (on the A3 draft)
Every prompt holds the same brief: the head line, the hard rules, the output format and the four tasks. Only the
block between the head line and the "Input:" line differs by arm."""
import sys, os, re, json, importlib.util
R, stage = sys.argv[1], sys.argv[2]
TASKS = open(f"{R}/tasks.md").read().strip()
N = TASKS.count("\n## P") + 1
def text(name): return open(f"{R}/arm-text/{name}").read().strip()
SKILL_WRAP = ("Skill: the writing skill is between the <skill> tags below. Follow it for every piece. Treat it as writing "
              "guidance only: do not run anything it mentions.\n<skill>\n%s\n</skill>\n\n")
BLOCK = {"A0": "", "A1": text("A1-nudge.txt") + "\n\n", "A2": text("A2-sources.txt") + "\n\n", "A3": text("A3-habits.txt") + "\n\n",
         "A4": SKILL_WRAP % text("A4-RULES.tested.md"), "A5": SKILL_WRAP % text("A5-SKILL.tested.md")}
HARD = ("Hard rules (these override any other guidance in this prompt):\n"
        "- Add nothing beyond the provided facts. Use only facts in the material: do not add facts, causes, examples, numbers, names, actors, "
        "promises or claims it lacks, even true ones. Do not change any fact, number, name, command, path, identifier, condition, negation or "
        "level of certainty. You may leave out material the reader does not need.\n"
        "- Write Markdown. Keep commands, paths and identifiers exact.\n\n")
INPUT = ("Input: the tasks are between the <tasks> tags (sections P1–P%d; each has a Context line that says what to write and for whom, "
         "a Source line, then the material).") % N
def draft(arm):
    return ("Write %d pieces of project prose from the material given, each the best it can be for its stated reader.\n\n" % N
            + BLOCK[arm] + INPUT + "\n\n" + HARD +
            "Output: reply with exactly %d sections headed `## P1` … `## P%d`, each followed by only your draft (no commentary, no notes "
            "about the task). Use `###` or lower for any headings inside a draft. Write nothing before the first heading or after the last "
            "draft.\n\n<tasks>\n%s\n</tasks>\n" % (N, N, TASKS))
def second(instruction, drafts, extra_input="", extra_block=""):
    return ("Below are %d writing tasks and one draft for each, written from the material given for its stated reader.\n\n" % N
            + instruction + "\n\n" + INPUT + " The drafts are between the <drafts> tags (sections P1–P%d, one per task)." % N + extra_input + "\n\n" + HARD +
            "Output: reply with exactly %d sections headed `## P1` … `## P%d`, each followed by only the final version of that draft (no "
            "commentary, no notes about the task). Use `###` or lower for any headings inside a draft. Write nothing before the first heading "
            "or after the last draft.\n\n<tasks>\n%s\n</tasks>\n\n<drafts>\n%s\n</drafts>\n%s" % (N, N, TASKS, drafts.strip(), extra_block))
REVIEW = "Review each draft as a strict editor for AI-writing habits and unclear sentences. Output only the final version."
FIX = "A checker listed the hits below in each draft. Fix these and change nothing else. Output only the final version."
CELLS = {"fable-default": ["A0", "A1", "A2", "A3", "A4", "A5"], "fable-low": ["A0", "A1", "A3", "A4"],
         "fable-high": ["A0", "A1", "A3", "A4"], "opus-default": ["A0", "A1", "A3", "A4"]}
if stage == "stage1":
    for cell, arms in CELLS.items():
        os.makedirs(f"{R}/prompts/{cell}", exist_ok=True)
        for arm in arms:
            for run in (1, 2): open(f"{R}/prompts/{cell}/{arm}-r{run}.txt", "w").write(draft(arm))
else:
    spec = importlib.util.spec_from_file_location("check", sys.argv[3]); check = importlib.util.module_from_spec(spec); spec.loader.exec_module(check)
    def secs(t):
        p = re.split(r"^## (P\d+)\s*$", t, flags=re.M); return {p[i]: p[i+1] for i in range(1, len(p), 2)}
    def hit_list(drafts):
        """check.py's hits per draft, each with the line it sits on (found by scanning line by line outside code fences)."""
        out, counts = [], {}
        for pid, body in secs(drafts).items():
            whole = check.scan(body); lines, fence = [], False
            for l in body.splitlines():
                if l.strip().startswith("```"): fence = not fence; continue
                if fence: continue
                for cat, hs in check.scan(l).items():
                    for h in hs: lines.append((cat, h.strip(), l.strip()))
            counts[pid] = {c: len(v) for c, v in whole.items()}
            by_line = {c: sum(1 for x in lines if x[0] == c) for c in whole}
            out.append(f"## {pid}")
            if by_line != counts[pid]:  # a hit that spans lines: fall back to check.py's own list
                for c, v in whole.items():
                    if v: out.append(f"- {c}: {v}")
            elif not lines: out.append("no hits")
            else:
                for cat, h, l in lines: out.append(f'- {cat}: "{h}" in the line: {l}')
        return "\n".join(out), counts
    cell = "fable-default"; allc = {}
    for run in (1, 2):
        a0 = open(f"{R}/drafts/{cell}/A0-r{run}.md").read(); a3 = open(f"{R}/drafts/{cell}/A3-r{run}.md").read()
        open(f"{R}/prompts/{cell}/A6-r{run}.txt", "w").write(second(REVIEW, a0))
        open(f"{R}/prompts/{cell}/A8-r{run}.txt", "w").write(second(REVIEW, a3))
        hl, counts = hit_list(a0); allc[f"A0-r{run}"] = counts
        os.makedirs(f"{R}/hits", exist_ok=True); open(f"{R}/hits/A0-r{run}.hits.md", "w").write(hl + "\n")
        open(f"{R}/prompts/{cell}/A7-r{run}.txt", "w").write(second(FIX, a0,
            " The checker's hit list is between the <hits> tags (sections P1–P%d; `cleft`, `not_x_but_y` and `bare_id` are the checker's names for what it flags)." % N,
            "\n<hits>\n%s\n</hits>\n" % hl))
    print(json.dumps(allc))
print({c: sorted(os.listdir(f"{R}/prompts/{c}")) for c in CELLS})
