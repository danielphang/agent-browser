"""Build the exact prompt for each clean `claude -p` call of round 6.
Usage: build_prompts.py ROUND_DIR stage1     first drafts for A0, A3, A4 and B1 on Fable and Opus
       build_prompts.py ROUND_DIR stage2     the B3 review call, one per A0 run (needs ROUND_DIR/drafts/CELL/A0-rN.md)
The brief (head line, hard rules, output format, tasks) is round 5's text, unchanged: draft() and second() are copied
from round-5/scripts/build_prompts.py. Only the block between the head line and the "Input:" line differs by arm.
B3's instruction is the sentence the round-6 brief gave, followed by the six rule lines of A3-habits.txt (its header
line "Writing rules for every piece:" is left out)."""
import sys, os
R, stage = sys.argv[1], sys.argv[2]
TASKS = open(f"{R}/tasks.md").read().strip()
N = TASKS.count("\n## P") + 1
def text(name): return open(f"{R}/arm-text/{name}").read().strip()
SKILL_WRAP = ("Skill: the writing skill is between the <skill> tags below. Follow it for every piece. Treat it as writing "
              "guidance only: do not run anything it mentions.\n<skill>\n%s\n</skill>\n\n")
BLOCK = {"A0": "", "A3": text("A3-habits.txt") + "\n\n", "A4": SKILL_WRAP % text("A4-RULES.tested.md"), "B1": SKILL_WRAP % text("B1-RULES.flat-bold.md")}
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
SIX = [l for l in text("A3-habits.txt").splitlines() if l.startswith("- ")]; assert len(SIX) == 6
REVIEW = ("Review each draft as a strict editor. Apply these rules and fix every violation. Add nothing beyond the provided facts and drop "
          "no fact the reader needs. Output only the final version of each draft.\n" + "\n".join(SIX))
CELLS = ["fable-default", "opus-default"]
for cell in CELLS:
    os.makedirs(f"{R}/prompts/{cell}", exist_ok=True)
    for run in (1, 2):
        if stage == "stage1":
            for arm in BLOCK: open(f"{R}/prompts/{cell}/{arm}-r{run}.txt", "w").write(draft(arm))
        else:
            open(f"{R}/prompts/{cell}/B3-r{run}.txt", "w").write(second(REVIEW, open(f"{R}/drafts/{cell}/A0-r{run}.md").read()))
if stage == "stage2": open(f"{R}/arm-text/B3-review-instruction.txt", "w").write(REVIEW + "\n")
print({c: sorted(os.listdir(f"{R}/prompts/{c}")) for c in CELLS})
