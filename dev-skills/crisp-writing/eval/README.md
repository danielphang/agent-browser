# crisp-writing eval

This folder records how the repo's writing skill was chosen and built, and how to test it again. It covers six
blind test rounds run from 2026-12-17 to 2026-12-19, the decision after each one, and the tools that produced the
numbers. The raw run data (every rewrite, every judge score, the answer keys) lives in
[`evidence/writing-skill-bakeoff/`](../../../evidence/writing-skill-bakeoff/REPORT.md).

## What we built

- **`../SKILL.md`**, a writing skill for the prose agents write here: docs, `REPORT.md` files, PR and issue text.
  It merges four public skills, adds a pass that rebuilds sentence voicing, and adds the owner's five house rules.
  `../SOURCE.md` says which rule came from which source, and lists every change by round.
- **`../RULES.md`**, a 455-word version of the protect rules, the house rules and the core voice rules. The repo's
  `CLAUDE.md` imports it, so every session and subagent starts with it (round 4). It sends long documents and
  rewrites to `SKILL.md`.
- **`../check.py`**, a checker that lists candidate Claude habits in a Markdown file: clefts ("is the part that"),
  "not X" forms ("X, not Y", "rather than", "instead of") and bare IDs. It flags candidates for a reader to judge.
- **This eval kit:** the rubric, the prompts, the scripts and the three report pages.

## How we got here

### Round 1: pick the best existing skill (2026-12-17)

**Question.** Which public writing skill turns our docs into crisp prose with no AI-writing tells, without changing
what they say?

**Method.** A research agent vetted 24 skills. It disqualified 7 (four tell the agent to run scripts or install
packages, three have no license) and cut 12 on fit, leaving 5 finalists. Each finalist and a no-skill control
rewrote six passages from the docs pages (PR #342) on the same model and brief. Two judge agents on different
models scored them blind against `rubric.md`, with the untouched original hidden among the versions.

**Result.** Humanizer (blader/humanizer v5.0.0) won with 95.8. Next came flutter-google-style (93.0), pstack
technical-writing (91.9), the original (90.4), the control (89.7), simple-english (80.9) and pstack unslop (72.9).
Unslop failed the fact check on one passage: to make a sentence active, it named an actor the source never named.

**Decision.** Install humanizer, with one local rule: add no facts.
Report: [`report/round-1.html`](report/round-1.html).

### Round 2: merge the skills and rebuild sentence voicing (2026-12-18)

**Why.** The owner found humanizer too light. It kept 65% of sentences word for word and left noun-heavy
"X is the holder of Y" sentences in place.

**What changed.** We merged humanizer, both pstack skills and the core of the Flutter Google-style skill
(about 900 words; its 15,000 words of reference files stayed out) into crisp-writing. We added a voice pass:
actor first, verbs in place of nouns, the point first. A new rule allows only actors the source names, because of
unslop's round-1 failure.

**Result.** Two crisp-writing runs scored 95.4 and 94.1, against 94.0 and 92.5 for two humanizer runs. Crisp-writing
took 11 of the 12 best-version picks and kept only 35% of sentences word for word. Both judges marked it down for
counting lead-ins ("The first proposal needs six changes:"), so we narrowed the rule that caused them.

**Decision.** Replace humanizer with crisp-writing. Report: [`report/round-2.html`](report/round-2.html).

### Round 3: the owner's house rules (2026-12-18)

**Why.** The owner found habits in round 2's best output that no skill fixed, for example "It is right, and it is
the part that produced the 40 merges." They asked for five rules:

1. No clefts such as "is the part that" or "the one that".
2. No "not X but Y" in any form, including "X, not Y", "rather than" and "instead of".
3. No false choices: two things presented as alternatives when both apply.
4. A plain description first, before names, codes and detail.
5. IDs secondary: an issue number, commit hash or finding code is never the subject or object of a sentence.
   Deleting every ID must leave the sentence readable.

**What changed.** The rules went into the skill and into the rubric (dimensions D2, D3 and D7, weights unchanged).
We wrote `check.py` and added three held-out passages from agent merge reports, which hold 18 of the 21 flagged
habits in the test set.

**Result.** The first judging found one fact-check failure: a run expanded the round label "r2" to "round 2" and
added an expectation the source only implied. We tried a four-line patch and judged all seven versions again on a
new shuffle. The unpatched house rules scored 96.2 and 94.3, the patch 94.8 and 94.4, the round-2 skill 93.3 and
humanizer 92.0. On the held-out passages the house rules scored 97.3 and 95.5. The checker's count fell from 21 in
the source to 1 or 2 per house-rule run.

**Decision.** Install the house rules. Drop the patch, which brought back "instead of" and bare IDs, but keep its
line "copy each ID exactly". Report: [`report/round-3.html`](report/round-3.html).

### Round 4: a short always-on rules file, and drafting from scratch (2026-12-18)

**Why.** The owner wants the standard in every session and subagent. Importing `SKILL.md` into every context costs about
5,200 tokens. The coordinator also asked for proof of the claim that Claude already follows the skill's general
advice, and for a test of drafting from scratch, which is the always-on use.

**What changed.** We wrote `../RULES.md` (455 words, about 1,000 tokens) with new examples. Every arm ran as a clean
`claude -p` outside the repo, with the skill text in the prompt. The rewrite test used round 3's nine passages plus
three new held-out passages. The drafting test gave four writing tasks built from repo material to arms with no
skill, `RULES.md` and the full skill.

**Result.** On rewrites, the two `RULES.md` runs averaged 88.8 and the two full-skill runs 87.1. `RULES.md` failed the
fact gate 2 times against 5, and `check.py` found 2 hits against 10. The full skill wrote better text when it passed
the gate: 97.1 against 92.6 on passing scores, 19 of 24 best picks, and 97.7 against 94.0 on the held-out passages.
`RULES.md` on Sonnet scored 92.7 with no gate fail. On drafting, the no-skill drafts had more mechanical tells (9
against 8), more `check.py` hits (32 against 17) and a lower D7 (4.00 against 4.56), so the claim fails all three of
its tests. The no-skill rewrite control scored 85.6, below the untouched original at 86.1.

**Decision.** Import `RULES.md` in `CLAUDE.md`. All three conditions fixed before the test held. Keep `SKILL.md` for
long documents and rewrites. Raw data: `evidence/writing-skill-bakeoff/round-4/`.

### Round 5: the smallest input that makes Claude apply the rules (2026-12-19)

**Why.** The owner asked how to "activate" rules Claude already knows, and whether a nudge of a line or two behaves
differently from detailed rules. The coordinator asked whether thinking effort changes the result. After the first
results the owner asked for two more tests: rules a model writes from its own knowledge, and a writer-reviewer
repair loop.

**Method.** Round 4's four drafting tasks, in clean `claude -p` runs, with twelve kinds of guidance: none (A0), a
13-word generic nudge (A1), two named style sources (A2), six one-line rules with no worked examples (A3, 72 words),
`../RULES.md` (A4), `../SKILL.md` (A5), a self-review call with no rules (A6), a call that fixes `check.py`'s hits
(A7), the six-line draft followed by the same self-review (A8), rules the model wrote when asked what a strict
editor would apply (A9, 686 words from Fable and 524 from Opus), a repair loop whose reviewer holds those rules
(A10), and the same loop with four house-rule lines added (A11). Fable ran all twelve at the CLI's default effort.
Fable at low and high effort ran A0, A1, A3 and A4, and Opus ran those four plus A9 and A10. Each cell has 2 runs of
4 drafts. Counts are reported in three classes: house rules Claude does not know unprompted (`check.py`), habits it
knows and still produces (bold-label items and scaffolding lead-ins), and habits it avoids by default (em dashes,
stock phrases, hedges, chatbot residue, trailing participles). Two judge models scored run 1 of each cell blind on
the fact gate, D3 and D7. The readout rule came with the brief: an arm matches on a class when its count over 8
drafts is at most max(`RULES.md`'s, `SKILL.md`'s) + 2.

**Result** (Fable at default effort unless stated).

- **House rules.** A nudge did nothing: 36 `check.py` hits with no guidance, 36 with the generic nudge and 36 with
  the named sources. The six one-line rules scored 7, `RULES.md` 8 and `SKILL.md` 7, with run-to-run gaps of 3 to 5.
  The six lines are the smallest arm that matches, on Fable and on Opus (11 against 9 for `RULES.md`). At low and
  high effort they miss the line (15 against a line of 6, and 5 against a line of 4).
- **Known habits.** The generic nudge cut bold-label items from 13 to 5 and is the smallest arm that matches. It
  misses the line at low effort (8 against 7). The flat line "No bold-label lists" left 3, 1, 0 and 0 across the four
  columns. `RULES.md` left 0, 3, 5 and 8, or 8, 8, 5 and 8 once bold labels over 40 characters are counted.
  Scaffolding lead-ins were too rare to compare (1 in 8 drafts with no guidance).
- **Habits Claude avoids.** No guidance was needed: 0 tells in 32 drafts.
- **Review steps.** After a self-review with no rules the drafts had 33 hits against 36. Run on the six-line draft,
  the same review raised the count from 7 to 22. The checker loop cleared all 36 hits and left the bold labels.
- **Rules the model wrote.** They hold none of the five house rules in full and scored 30 on Fable and 36 on Opus,
  against 8 and 9 for `RULES.md`. On bold labels and lead-ins they matched.
- **Repair loop.** 14 of 24 documents hit the cap of 3 reviews. With the model's own rules the loop ended at 35
  hits against 36 (on Opus, 25 against 34). With the house-rule lines it ended at 7, the six-line arm's score, for 52,284 tokens per
  document against 3,992. The final texts were 17% to 38% longer than the drafts.
- **Effort.** High effort cost 2.1 to 2.5 times the output tokens and passed the effect rule on 2 of 12 measures.
- **Fact gate.** Gate fails did not separate the arms on Fable. One text failed 1 to 3 times of 8 across packets.

**Decision.** No rules file changed in this round. The round recommends keeping `RULES.md` as the always-on import,
testing a flat "No bold-label lists" line in it, giving any review pass the house rules, running `check.py` on
posted prose, leaving effort at the default, and adopting neither the model's own rules nor the repair loop. Raw
data: `evidence/writing-skill-bakeoff/round-5/`.

### Round 6: three ideas round 5 left untested (2026-12-19)

**Why.** Round 5 recommended a flat "No bold-label lists." line in `../RULES.md` and a review pass that carries the
house rules, and it found six one-line rules as good as `RULES.md` on the house rules at default effort. None of
the three had a direct test.

**Method.** Round 5's four tasks, brief and clean `claude -p` runs, on Fable and on Opus at default effort, 2 runs
of 4 drafts per cell. Five arms: the brief alone (A0), the six lines (A3), `RULES.md` (A4), `RULES.md` with the
bold-label phrase replaced by the flat line (B1), and the A0 draft followed by one review call that carries the six
lines (B3). Class 2 now counts bold-led list items of any length. Counts are also pooled with round 5's runs of A0,
A3 and A4 (16 drafts). Two judge models scored run 1 of each cell blind, in one packet per writer model, with round
5's two anchors in each. Three readout rules came with the brief.

**Result.**

- **Flat bold-label line.** Bold-led items fell from 8 to 3 on Fable and from 7 to 0 on Opus, more than the
  run-to-run gaps of 3 and 1. The safety rule passes on Fable (class 1: 8 against 8; gate fails 0 against 2 of 8).
  It fails on Opus by one hit (class 1: 16 against a line of 15; gate fails 2 against 3 of 8).
- **Six lines as the always-on text.** Adequate on Opus and short of adequate on Fable, where the pooled class-1
  sum is 26 against a line of 20. One Fable draft holds 13 of the 26.
- **Review pass with the six lines.** It matches `RULES.md` on every class on both models: class 1 ended at 4 and 4
  against 8 and 13, with no bold-led items. It costs about twice the tokens per document. On Opus it kept two
  statements the judges had failed in the draft.
- **Judging noise.** Across six packets the same anchor text failed the gate 0 to 3 times of 8, and its mean D3
  moved by up to 0.50.

**Decision.** No rules file changed in this round. The round recommends making the B1 edit in `RULES.md`, with the
Opus miss of one hit left to the owner, keeping `RULES.md` as the always-on text, and using the review call with
the six lines where prose is posted and a second call is affordable. Raw data:
`evidence/writing-skill-bakeoff/round-6/`.

### Round 7: proof for the flat line and for a review pass (2026-12-20)

**Why.** The owner approved the flat bold-label line on condition that it costs no accuracy, and a review pass for
posted prose on condition that a judge proves uplift.

**Method.** One script, `evidence/writing-skill-bakeoff/round-7/scripts/prove.py`, runs the drafts, the review
calls, the counts, the blind packets, the judge calls and the decision rules. Three arms on Fable and Opus, 4 runs
of the 4 tasks each: `RULES.md` (R), `RULES.md` with the flat line (F), and the F draft after one review call (FV).
Two judge models scored every draft as clean `claude -p` calls. From the repo root:

```sh
python3 evidence/writing-skill-bakeoff/round-7/scripts/prove.py --score-only   # tables and verdict from saved replies, no model call
python3 evidence/writing-skill-bakeoff/round-7/scripts/prove.py --try N        # run review-vN.txt on the saved F drafts, judge and score
python3 evidence/writing-skill-bakeoff/round-7/scripts/prove.py --try 4        # review-v1.txt on fresh F drafts and the two held-out tasks, with paired judges
```

A call whose saved reply exists is skipped, and no call starts once the saved replies' cost reaches $45.

**Result.**

- **Flat line.** It costs no accuracy by the rule: F failed the fact gate 13 times of 64 judgments against 15 for
  R, within the limit on each model, and no fail reason found only under F occurs in 2 F drafts. Bold-led items
  fell from 12 to 2 on Fable and from 19 to 0 on Opus.
- **Review pass.** Not proven. Three versions of the review instruction raised the mean of D3 and D7 by 0.06 to
  0.14, against the 0.25 required. Each version lowered the mechanical counts and the gate fails at 2.1 to 2.3
  times the tokens per document. A fourth try ran `review-v1.txt` on fresh drafts and two held-out tasks under a
  revised rule with a paired judge (reviewed draft wins minus first draft wins of 24 judgments, at least 6). Fable
  passed with +6 and Opus failed with +3, so the claim is not proven under the revised rule.
- **Judging noise.** One unchanged anchor text moved by up to 0.44 between packets.

**Decision.** No rules file changed in this round. The round recommends the flat-line edit and does not recommend
the review pass on this evidence. Raw data: `evidence/writing-skill-bakeoff/round-7/`.

## Decisions at a glance

| Decision | Why | Evidence |
|---|---|---|
| Score with a fact-check gate before style | Incorrect documentation is worse than missing documentation (Write the Docs) | `rubric.md`, Gate G |
| Hide the untouched original among the versions | Every skill must beat "leave it alone" | round 1: no-skill control scored below the original |
| Two judges on different models, separate agents, no key | One judge's taste is not a standard | `judge/` in each evidence round |
| Allow only actors the source names | Round 1's unslop failure | round 1, P1 |
| Merge four skills into one | The owner wanted heavier edits than humanizer made | round 2 |
| Two runs per skill | One run's score varies by about 1.5 to 1.9 points | rounds 2 and 3 |
| Held-out passages | The six earlier passages had shaped the rules | round 3 |
| Drop the round-3 patch | It scored no higher and brought back flagged habits | round 3, second judging |
| Load `RULES.md` in every context, and `SKILL.md` on demand | Fewer gate fails and checker hits than the full skill, at a fifth of the tokens | round 4 |
| Run arms as clean `claude -p` with the skill in the prompt | The repo's `AGENTS.md` names the skill, so an agent in the repo is no clean control | round 4 |
| Test drafting as well as rewriting | The always-on use is writing from scratch | round 4 |
| Show judges every line the writers saw | Round 4's packet hid the `Source:` line and caused 8 gate fails | round 5 |
| Put two anchor versions in every judge packet | The same text failed the gate 1 to 3 times of 8 across packets | round 5 |
| Report counts per rule class, with both runs | A total hides that one class needs rules and another needs none | round 5 |
| Count bold-led list items of any length | `tells.py` stops at 40 characters of bold and missed 9 of 16 `RULES.md` items on Fable | round 6 |

## What we learned

- **Active voice and fidelity pull against each other.** Naming the actor is good style until the source names none.
  The skill now says to rephrase with what the source has.
- **Describing IDs invites invention.** "Say what it is in words" led one run to expand and interpret an ID. The skill
  now says to copy IDs exactly and describe them only with the source's words.
- **A loosened rule spreads.** Allowing "rather than" for real two-option comparisons brought back "instead of" and
  bare IDs in unrelated sentences.
- **Fact-check calls on borderline cases are noisy.** One run failed in the first judging and passed in the second.
  The same control text scored 89.7 in round 1 and 78.8 in round 2.
- **Watch for leaks.** Until round 3 the skill's mode list used "Keep the inner shape.", which names the subject of a
  test passage. Runs without it scored the same on that passage. A scan for shared 4-word sequences missed this leak,
  because the example reused the passage's topic in different words. Read new examples against the passages.

- **Listing a rule is no proof of applying it.** Clean sessions named bold labels as an AI habit, and the no-skill
  rewrite raised them from 6 to 21. Before cutting a rule as already known, run the no-guidance arm and count.
- **A generic nudge does not teach a house rule.** "Write clear, plain prose with no AI-writing habits" left the
  bare-ID count unchanged on Fable (34 and 34). One flat line that names the habit removed most of them.
- **A review pass with no rules can undo the rules.** In one arm with two runs, the reviewer restored the source's
  bare IDs and "instead of".
- **A flat rule may beat a qualified one.** "No bold-label lists" left fewer bold labels than `RULES.md`'s "bold
  labels that repeat their line" in three of four columns, and in all four once long labels are counted. The cause
  is an inference.
- **A model's own rules lack the house rules and ask for named actors.** In all six loop runs a reply that started
  with no actor for "not computed yet" ended with "I". That the reviewer's rules caused it is an inference.
- **A reviewer often is not satisfied.** In the repair loop 14 of 24 documents never got "none" in 3 reviews, and
  the documents grew by 17% to 38%.
- **Freeze a counting pattern, then hand-check it.** Round 5's first lead-in pattern found 15 of 32 lead-in
  occurrences.

## Files

| Path | What it is |
|---|---|
| `rubric.md` | Gate G (fact check) and D1–D7 with anchors and weights, including the house rules |
| `prompts/rewrite.md` | The brief each rewrite agent gets |
| `prompts/judge.md` | The brief each judge gets |
| `scripts/blind.py` | Shuffles the versions into labels per passage and writes the judge packet and the key |
| `scripts/score.py` | Unblinds the judges' scores and applies the weights |
| `scripts/voice.py` | Edit depth: sentences kept word for word, words changed, passives, sentence length |
| `scripts/tells.py` | Counts mechanical AI tells per passage (em dashes, stock phrases, bold-label items) |
| `scripts/build_report.py` | Builds a report page from a scored round |
| `report/round-{1,2,3}.html` | The three report pages, standalone (fonts load from Google Fonts) |
| `report/head.html`, `report/round-3/` | The parts `build_report.py` assembles |
| `evidence/writing-skill-bakeoff/round-5/scripts/` | The drafting-test scripts: prompt builder, clean runner, `extra_arms.py` (model-written rules and the repair loop), `leadins.py` (scaffolding lead-ins), the fixed `tells.py`, `blind.py` with anchors, `measure.py`, `tables.py` and `loops_report.py` |
| `evidence/writing-skill-bakeoff/round-6/scripts/` | Round 6's copies: `measure.py` with the any-length bold count and pooling over two rounds, `tables.py` with the three readout rules, `leadin_candidates.py` for the blind hand check |

## How to run an eval

Work in a scratch folder. Keep the key folder separate from the round folder so the judges can't read it.

```sh
R=/path/to/scratch/round-4      # passages.md, rubric.md, arms/, judge/
K=/path/to/scratch/round-4-key  # key.json only
E=dev-skills/crisp-writing/eval
```

1. **Ask the owner.** Show the owner three no-skill drafts of the real document types and record each objection as
   a candidate rule and a rubric line.
2. **Decide first.** Write down the use the text will have (drafting, rewriting or review), the rule that will pick
   the winner, and the result that ends the work. Build the tasks for that use. Change none of the three after the
   first arm runs.
3. **Passages.** Write `$R/passages.md`: sections `## P1` … `## Pn`, each with a `Context:` line (who reads it and
   why) and a `Source:` line, then the passage, 100 to 300 words. Include passages the skill's examples were not
   drawn from.
4. **Rubric.** Copy `rubric.md` to `$R/`. If you change it, say so at the top and keep the weights unless you mean to
   change what wins.
5. **Rewrites.** Start one agent per arm with `prompts/rewrite.md`. Run each skill at least twice. Keep the exact
   skill text each arm used, next to the results. For a clean arm, run `claude -p --setting-sources "" --tools ""`
   from an empty folder outside the repo with the skill text in the prompt, as round 4 did
   (`evidence/writing-skill-bakeoff/round-4/scripts/`). Inside the repo, `AGENTS.md` points every agent at the skill.
6. **Blind.** `python3 $E/scripts/blind.py $R $K <seed>`. The untouched original is added automatically.
7. **Judge.** Start two judges with `prompts/judge.md`, on different models.
8. **Score.** `cp $K/key.json $R/judge/`, then
   `python3 $E/scripts/score.py $R $K $R/judge/judge-opus.json $R/judge/judge-fable.json`.
9. **Measure.** `python3 dev-skills/crisp-writing/check.py --json $R/passages.md $R/arms/*.md` for the house-rule
   habits, `python3 $E/scripts/voice.py $R` for edit depth, `python3 $E/scripts/tells.py $R/passages.md $R/arms/*.md`
   for mechanical tells.
10. **Record.** Copy `$R` (with the key) to `evidence/writing-skill-bakeoff/round-N/` and add a section to its
    `REPORT.md`. Update `../SOURCE.md` with what changed in the skill. Install the text the judges scored. A line
    written after the judging goes in Open items and enters the skill only after a round that includes it.

## How to build the report

1. Make a folder like `report/round-3/` with three files:
   - `compare.json`: the two arms to compare side by side, a second run, and five passages with a title and a
     one-line "why" each. Pick at least one passage where the new skill lost.
   - `body.html`: the narrative, with `{{CMP}}` where the comparisons go.
   - `style.html`: the page CSS, which you can copy from `report/round-3/style.html`.
2. Run `python3 scripts/build_report.py <round dir> report/round-N report/round-N.html` from this folder. The
   script adds the text of both versions, both judges' notes, the scores and the checker counts.
3. Check every number and every "why" line against the texts and the scores before you publish.
4. Run `../check.py` on `body.html`. Hits inside quoted examples are fine. Anything else should be rewritten.

To confirm the kit works, rebuild round 3:

```sh
python3 scripts/build_report.py ../../../evidence/writing-skill-bakeoff/round-3 report/round-3 /tmp/round-3.html
cmp /tmp/round-3.html report/round-3.html && echo identical
```

## Open items

- Round 4 ran the three lines added after round 3. One full-skill run dropped "is right" from the owner's P4
  sentence and failed the gate. The stacked-verdict example has the same shape as that sentence and may have caused
  it. The other run kept "is right". The example taught dropping a verdict, so it was removed after round 4 (untested).
- The owner's example sentence is only partly fixed: round 4 wrote "This shape is right, and it produced the 40
  merges." (full skill) and "It is right, and it produced the 40 merges." (`RULES.md`).
- On passing text, `RULES.md` scores about 4.5 points below the full skill. A task that loads only `RULES.md` writes
  a little worse than one that reads `SKILL.md`.
- `scripts/blind.py` still strips each `Source:` line. For a drafting test, use
  `evidence/writing-skill-bakeoff/round-5/scripts/blind.py`, which shows the judges each task in full.
- `scripts/tells.py` still counts "unlocked" as a stock phrase and a dash in an empty table cell. The round-5 copy
  fixes both. Both copies count a bold label only up to 40 characters, so longer bold lead-ins go uncounted.
- Round 5's tasks drew no clefts and no script detects a false choice, so drafting has no measure for those two
  house rules yet.
- Round 7's uplift rule for a review pass asks for 0.25 on the mean of D3 and D7, and one unchanged text moved by
  up to 0.44 between judge packets. On its held-out reply the paired judges preferred the first draft, which kept an
  announcing sentence and labels that the review's rules remove.
- Round 6 tested round 5's flat "No bold-label lists." line and a single review pass with the six lines. `RULES.md`
  now holds the flat line, in the text rounds 6 and 7 scored. The review pass was not adopted.
- The "No lead-in sentences that announce what follows" line showed no effect in rounds 5 and 6. After round 7 the
  owner removed the counting lead-in rule from `RULES.md`. No round has tested `RULES.md` without it. `SKILL.md` still
  holds its lead-in rule.
- Gate strictness varied by judge agent in round 5: one Opus judge failed 11 of 28 drafts where the Fable judge
  failed 1.
- The full skill has not been run on Sonnet.
- Every source, rewrite and score came from Claude models. No judge from another vendor has been used.
- The skill is guidance. Only the reviewer step in the build workflow checks prose against it.
