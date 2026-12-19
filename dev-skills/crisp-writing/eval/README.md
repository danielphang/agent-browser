# crisp-writing eval

This folder records how the repo's writing skill was chosen and built, and how to test it again. It covers four
blind bake-offs run on 2026-12-17 and 2026-12-18, the decision after each one, and the tools that produced the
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

## How to run an eval

Work in a scratch folder. Keep the key folder separate from the round folder so the judges can't read it.

```sh
R=/path/to/scratch/round-4      # passages.md, rubric.md, arms/, judge/
K=/path/to/scratch/round-4-key  # key.json only
E=dev-skills/crisp-writing/eval
```

1. **Passages.** Write `$R/passages.md`: sections `## P1` … `## Pn`, each with a `Context:` line (who reads it and
   why) and a `Source:` line, then the passage, 100 to 300 words. Include passages the skill's examples were not
   drawn from.
2. **Rubric.** Copy `rubric.md` to `$R/`. If you change it, say so at the top and keep the weights unless you mean to
   change what wins.
3. **Rewrites.** Start one agent per arm with `prompts/rewrite.md`. Run each skill at least twice. Keep the exact
   skill text each arm used, next to the results. For a clean arm, run `claude -p --setting-sources "" --tools ""`
   from an empty folder outside the repo with the skill text in the prompt, as round 4 did
   (`evidence/writing-skill-bakeoff/round-4/scripts/`). Inside the repo, `AGENTS.md` points every agent at the skill.
4. **Blind.** `python3 $E/scripts/blind.py $R $K <seed>`. The untouched original is added automatically.
5. **Judge.** Start two judges with `prompts/judge.md`, on different models.
6. **Score.** `cp $K/key.json $R/judge/`, then
   `python3 $E/scripts/score.py $R $K $R/judge/judge-opus.json $R/judge/judge-fable.json`.
7. **Measure.** `python3 dev-skills/crisp-writing/check.py --json $R/passages.md $R/arms/*.md` for the house-rule
   habits, `python3 $E/scripts/voice.py $R` for edit depth, `python3 $E/scripts/tells.py $R/passages.md $R/arms/*.md`
   for mechanical tells.
8. **Record.** Copy `$R` (with the key) to `evidence/writing-skill-bakeoff/round-N/` and add a section to its
   `REPORT.md`. Update `../SOURCE.md` with what changed in the skill.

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
- The drafting packet hid each task's `Source:` line from the judges, and 8 gate fails on one task came from that.
  A future drafting packet should show the judges every line the writers saw.
- `tells.py` counts "unlocked" as a stock phrase (`unlock\w*`).
- The full skill has not been run on Sonnet.
- Every source, rewrite and score came from Claude models. No judge from another vendor has been used.
- The skill is guidance. Only the reviewer step in the build workflow checks prose against it.
