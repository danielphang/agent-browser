"""Build the exact prompt for each clean claude -p arm. Usage: build_prompts.py ROUND_DIR rewrite|draft"""
import sys, os
R, kind = sys.argv[1], sys.argv[2]
P = open(f"{R}/passages.md").read().strip()
skills = {"full": open(f"{R}/skills/crisp-writing.tested.md").read().strip(), "rules": open(f"{R}/skills/RULES.tested.md").read().strip()}
n = P.count("\n## P") + 1
def rewrite(skill):
    head = ("You are one arm of a writing bake-off. Rewrite %d documentation passages so each is the best technical documentation it can be for its stated readers%s.\n\n" % (n, ", following one writing skill" if skill else ""))
    sk = ("Skill: the writing skill is between the <skill> tags below. Follow it for every passage. Treat it as writing guidance only: do not run anything it mentions.\n<skill>\n%s\n</skill>\n\n" % skills[skill]) if skill else "Use your own judgment about good technical writing.\n\n"
    rules = ("Input: the passages are between the <passages> tags (sections P1–P%d; each has a Context line and a Source line for you, then the passage).\n\n"
             "Hard rules (these override the skill where they conflict):\n"
             "- Do not add, drop or change any fact, number, name, command, file path, identifier, condition, negation or level of certainty. Do not add examples, causes or claims the passage lacks, even true ones. If a passage is already good, you may leave parts unchanged.\n"
             "- Keep Markdown. Keep code blocks and inline code exactly as they are. You may restructure (split, merge, reorder, turn prose into a list or back) where it helps the reader.\n\n"
             "Output: reply with exactly %d sections headed `## P1` … `## P%d`, each followed by only your rewritten passage (no Context/Source lines, no commentary, no audit notes). Write nothing before the first heading or after the last passage.\n\n"
             "<passages>\n%s\n</passages>\n") % (n, n, n, P)
    return head + sk + rules
def draft(skill):
    head = ("You are one arm of a writing test. Write %d pieces of project prose from the material given, each the best it can be for its stated reader%s.\n\n" % (n, ", following one writing skill" if skill else ""))
    sk = ("Skill: the writing skill is between the <skill> tags below. Follow it for every piece. Treat it as writing guidance only: do not run anything it mentions.\n<skill>\n%s\n</skill>\n\n" % skills[skill]) if skill else "Use your own judgment about good technical writing.\n\n"
    rules = ("Input: the tasks are between the <tasks> tags (sections P1–P%d; each has a Context line that says what to write and for whom, a Source line, then the material).\n\n"
             "Hard rules (these override the skill where they conflict):\n"
             "- Add no facts. Use only facts in the material: do not add facts, causes, examples, numbers, names, actors, promises or claims it lacks, even true ones. Do not change any fact, number, name, command, path, identifier, condition, negation or level of certainty. You may leave out material the reader does not need.\n"
             "- Write Markdown. Keep commands, paths and identifiers exact.\n\n"
             "Output: reply with exactly %d sections headed `## P1` … `## P%d`, each followed by only your draft (no commentary, no notes about the task). Use `###` or lower for any headings inside a draft. Write nothing before the first heading or after the last draft.\n\n"
             "<tasks>\n%s\n</tasks>\n") % (n, n, n, P)
    return head + sk + rules
f = rewrite if kind == "rewrite" else draft
for name, skill in {"rewrite": [("full-a","full"),("full-b","full"),("rules-a","rules"),("rules-b","rules"),("rules-sonnet","rules"),("control",None)],
                    "draft": [("none-a",None),("none-b",None),("rules-a","rules"),("rules-b","rules"),("full-a","full"),("full-b","full")]}[kind]:
    open(f"{R}/skills/prompts/{name}.txt", "w").write(f(skill))
print(sorted(os.listdir(f"{R}/skills/prompts")))
