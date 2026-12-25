# Writing-skill bake-off (round 1 2026-12-17, rounds 2 to 4 2026-12-18, rounds 5 and 6 2026-12-19, round 7 2026-12-20)

Stage: tooling selection · Verdict: **crisp-writing**, installed at `dev-skills/crisp-writing/`. Round 1 picked
humanizer (blader/humanizer v5.0.0). Round 2 merged humanizer, both pstack skills and the Flutter style skill into
crisp-writing, added a sentence-voicing pass, and beat humanizer in a second blind test. Round 3 added the owner's
house rules (clefts, "not X but Y" forms, false choices, plain description first, IDs kept secondary) and tested them
on three held-out passages as well. Round 4 tested a 455-word rules file, `RULES.md`, as the text every session
loads, and tested drafting from scratch for the first time. Round 5 measured the smallest prompt text that makes
Claude apply the rules when it drafts, whether thinking effort changes the result, and what a model's own rules and
a writer-reviewer repair loop add. Round 6 tested three ideas round 5 left open: a flat "No bold-label lists." line
in `RULES.md`, six one-line rules as the always-on text, and one review pass that carries those six lines. Round 7
tested two changes the owner approved on condition of proof: the flat line passed its accuracy test, and a review
pass for posted prose missed its uplift test in three tries and, on Opus, a revised test in a fourth. Rounds 2 to 7
are at the end.
The rubric, prompts, scripts and report pages are kept with the skill in `dev-skills/crisp-writing/eval/`.

Question: which agent writing skill best turns our technical docs into crisp prose with no AI-writing tells, without
changing what they say?

## Method

1. **Candidates.** A research agent vetted 24 writing skills for license, safety (no scripts to run, no injected
   instructions), fit for technical docs and adoption, and picked 5 with different approaches. The list and the
   reasons for each exclusion are in `candidates.md`. The fetched sources are recorded in `finalists/*.txt`.
2. **Rubric.** `rubric.md` defines a pass/fail fidelity gate (no fact, number, name, path, condition or certainty
   added, dropped or changed) and seven weighted dimensions. The sources are the Google developer documentation style
   guide, the Microsoft Writing Style Guide, digital.gov plain language, Diátaxis, Write the Docs, and Wikipedia's
   "Signs of AI writing" for the AI-tell dimension.
3. **Passages.** `passages.md` holds six passages (94–181 words) from the pages in PR #342: product brief prose, a
   user-journey card, the brief's opening, a design verdict list, a review list and a design rationale.
4. **Arms.** Six rewrites, each by a fresh agent on the same model with the same brief, including "add no facts".
   Five followed one skill each. The **control** followed no skill. Each agent read only the passages and its own
   skill. The output is in `arms/`.
5. **Blind judging.** `scripts/blind.py` shuffled the six rewrites plus the untouched **original** into labels A–G,
   in a different order per passage. The key is `judge/key.json`. Two separate judge agents on different models
   (Opus 5.5 and Fable 5.2) saw only `rubric.md` and `judge/packet.md`. They wrote `judge/judge-*.json`.
   `scripts/score.py` unblinded the scores and weighted them into `judge/scores.json`.
6. **Mechanical tells.** `scripts/tells.py` counted countable tells per passage. The result is in `tells-all.json`.

## Results

| arm | mean (0–100) | Opus judge | Fable judge | gate fails | D3 clarity | D7 AI tells |
|---|---|---|---|---|---|---|
| **humanizer** | **95.8** | 94.5 | **97.0** | 0/12 | 4.50 | **5.00** |
| flutter-google-style | 93.0 | 93.0 | 93.0 | 0/12 | 4.58 | 4.50 |
| pstack-technical-writing | 91.9 | **94.8** | 89.0 | 0/12 | 4.67 | 4.17 |
| original (no rewrite) | 90.4 | 89.3 | 91.5 | 0/12 | 3.42 | 4.92 |
| control (no skill) | 89.7 | 91.2 | 88.2 | 0/12 | 4.58 | 4.08 |
| simple-english | 80.9 | 82.8 | 79.0 | 0/12 | 4.08 | 4.00 |
| pstack-unslop | 72.9 | 75.0 | 70.8 | 2/12 | 4.50 | 4.25 |

Per passage, humanizer scored between 93.5 and 97.0. Flutter won the most single passages (7 of 12 judge picks) but
fell to 76.5 on P1 and doubled the bold-label list items (12, against 6 in the original). Both judges failed
unslop's P1, which added an actor ("abx hands the remaining risk to a human") that the source did not name.

## Why humanizer

- It had the highest mean under the combined score and ranked in the top two under both judges. The Opus judge
  had it 0.3 points behind pstack-technical-writing, which is a tie. The Fable judge put it 4 points clear.
- It was the most consistent arm (93.5–97.0 per passage), with no gate fails.
- It was the only arm that scored above the untouched original on AI tells (5.00 against 4.92) while also raising
  clarity (4.50 against 3.42).
- The judges' notes say the same thing in different words. It made targeted fixes (a buried verb, an unanchored
  "It", a run-on list of reasons) and left the rest alone, including all of P3, which needed nothing.

The control matters too. A rewrite with no skill scored below leaving the text alone (89.7 against 90.4). It added
scaffolding ("Each usual route falls short", "Suppose… Then") and bold labels on every item.

## Caveats

- The sample is small: six passages and two judges. The 2.8-point gap to second place is a consistent lead, not a
  proven one.
- Claude wrote the original pages, and Claude models wrote and judged every arm. A judge from another vendor was
  not used.
- The originals already had almost no mechanical tells, so this tested editing restraint and clarity more than
  slop removal.
- Humanizer's own text allows adding "a fact you know to be true". Every arm ran with "add no facts", and the
  merged skill makes "add no facts" its first rule.

## Round 2: merged skill with a voicing pass (2026-12-18)

The owner found humanizer too light: it kept 65% of sentences word for word and left noun-heavy, "X is Y" sentences
in place. Round 2 tested a merged skill built to change sentence voicing.

**The skill.** `dev-skills/crisp-writing/SKILL.md` (about 1,900 words) merges humanizer, pstack unslop, pstack
technical-writing and the core of flutter-google-style. The Flutter core is about 900 words, so it went in. Its 15,000
words of reference files did not. The skill adds a voice pass that tests every sentence: actor first, verbs instead
of nominalizations, no hidden-action copulas, the point first. It allows only actors the source names, because
round 1 failed unslop for inventing one. `dev-skills/crisp-writing/SOURCE.md` lists what came from where.

**Method.** Round 1's passages, rubric and arm brief, unchanged. New arms: two independent runs of crisp-writing
(`crisp-a`, `crisp-b`) and a fresh run of humanizer (`humanizer-r2`), to measure run-to-run noise. Reused: round 1's
humanizer text (`humanizer-r1`), control text and the original. Six versions per passage, blinded A–F with a new
shuffle. Two new judge agents (Opus 5.5, Fable 5.2) scored them. `round-2/scripts/voice.py` measured edit depth.

| arm | mean | Opus | Fable | gate fails | D2 front-load | D3 clarity | D4 concision | D7 AI tells | sentences kept verbatim | words changed |
|---|---|---|---|---|---|---|---|---|---|---|
| **crisp-b** | **95.4** | **96.0** | **94.8** | 0/12 | **4.75** | **4.83** | 4.67 | 4.58 | 35% | 19% |
| **crisp-a** | 94.1 | 94.2 | 94.0 | 0/12 | 4.58 | 4.67 | 4.50 | 4.50 | 36% | 21% |
| humanizer-r1 | 94.0 | 94.0 | 94.0 | 0/12 | 4.25 | 4.42 | **5.00** | 4.83 | 65% | 11% |
| humanizer-r2 | 92.5 | 92.7 | 92.3 | 0/12 | 4.17 | 4.08 | 4.92 | **4.92** | 65% | 8% |
| original | 89.6 | 89.3 | 89.8 | 0/12 | 3.75 | 3.50 | 5.00 | 4.92 | 100% | 0% |
| control | 78.8 | 73.2 | 84.5 | 1/12 | 4.58 | 4.17 | 4.25 | 3.67 | 31% | 20% |

- Crisp-writing averaged 94.75 over its two runs, against 93.25 for humanizer's two. It took 11 of the 12 per-passage
  "best" picks: 7 for crisp-b, 4 for crisp-a, 1 for humanizer-r1 (P5, Opus judge).
- The gain is in front-loading (D2) and clarity (D3), where the voicing pass works. The cost is a small loss in
  concision (D4) and AI tells (D7). Both judges named the cause: counting or framing lead-ins ("The first proposal
  needs six changes:", "for three reasons", "this happens:") and bold labels cut to one word ("**Done.** Done means
  merged"). Crisp-b's weakest passage was P5 (82.5) for that reason.
- Run-to-run noise is about 1.5 points for each skill, as large as the gap between the means. The best-pick count
  (11 of 12) is the stronger signal.
- The same texts scored differently across rounds. Control fell from 89.7 to 78.8 because the Opus judge failed its
  P6 for an implied causal claim ("A GitHub issue avoids both:"), which the round-1 judges passed. Compare arms
  within a round, not across rounds.

**Change after the test (not re-tested).** The lead-ins came from the Google rule "introduce a list with a complete
sentence". The installed skill now allows only a lead-in the source supports, and it says to keep a label's
meaning. `round-2/crisp-writing.tested.md` is the exact text the judges scored.

## Round 3: the owner's house rules (2026-12-18)

The owner found Claude habits in round 2's best output that no skill fixed. One example is "It is right, and it is
the part that produced the 40 merges." The owner asked for five rules: no clefts such as "the part that", no
"not X but Y" in any form, no false choices, a plain description first, and IDs kept secondary. Round 3 added them to
the skill (sections 2 and 3) and to the rubric (dimensions D2, D3 and D7, weights unchanged). `round-3/rubric.md`
records the change.

**Passages.** The six from rounds 1 and 2, plus three held-out passages from agent merge reports, which are dense
with bare IDs: the status paragraph of the pacing-limit report, the deferred list of the close-tab report, and the
decisions list of the contenteditable report. See `round-3/passages.md`.

**Checker.** `round-3/scripts/check.py` (installed as `dev-skills/crisp-writing/check.py`) counts clefts, "not X"
forms and bare IDs. It flags candidates. A reader decides whether each one stays.

**First judging, 5 versions.** The new rules removed nearly every flagged pattern. One run lost a passage to the
fact check: it expanded the round label "r2" to "round 2" and added "The next command should go to the opener".
The judges' notes also flagged two-item lists, runs of short sentences, and an awkward rewrite of a real two-option
comparison. Results are in `round-3/judge-first/`.

**Patch, then a fresh judging of 7 versions.** A patch (`round-3/crisp-writing-v3.1.tested.md`) added four lines:
copy IDs exactly, allow "X rather than Y" for two real options, join runs of short sentences, and use lists only for
three or more items. Two new runs of the patched skill joined the packet. Two new judges scored all seven versions
on a fresh shuffle (`round-3/judge/`).

| version | mean | best picks (of 18) | held-out passages | gate fails | flagged patterns (checker) |
|---|---|---|---|---|---|
| **house rules, run A** | **96.2** | 5 | **97.3** | 0/18 | 1 |
| **house rules, run B** | 94.3 | 4 | 95.5 | 0/18 | 2 |
| patched, run A | 94.8 | 5 | 96.5 | 0/18 | 4 |
| patched, run B | 94.4 | 3 | 90.8 | 0/18 | 10 |
| round-2 skill | 93.3 | 1 | 92.0 | 0/18 | 9 |
| humanizer | 92.0 | 0 | 93.7 | 0/18 | 9 |
| original | 84.4 | 0 | 83.2 | 0/18 | 21 |

- **The house rules won.** They led on both the rubric and the checker, and they did best on the held-out passages.
- **The patch did not help.** Its allowance for "X rather than Y" brought back bare IDs and "instead of". It was dropped,
  except for the line "copy each ID exactly", which guards against the one gate failure.
- **The fact check is noisy on borderline calls.** The run that failed in the first judging passed in the second.
- **The owner's example sentence is only partly fixed.** The house-rule runs wrote "It is right, and it produced the
  40 merges." "The part that" is gone; the stacked verdict remains. A generic example for that pattern was added
  after the test.

**A leak, found and measured.** From round 2 until this round, the skill's mode list used "Keep the inner shape." as
an example. That phrase names the subject of a test passage. The patched runs used a neutral example and scored
98.5 and 96.5 on that passage, against 96.5 and 97.0 for the house-rule runs. The leak did not change the result.

**Installed version.** The house-rule text, plus the "copy each ID exactly" line, the stacked-verdict example and a
pointer to `check.py`. Those three additions are untested. `round-3/crisp-writing-v3.tested.md` is the exact text the
judges scored.

## Round 4: a short always-on rules file, and drafting from scratch (2026-12-18)

The owner wants the writing standard in every session and every subagent. `CLAUDE.md` can import a file into each
context, and the full `SKILL.md` measured 5,230 tokens in this round's prompts. Round 4 asked whether a short rules
file, `dev-skills/crisp-writing/RULES.md` (455 words, about 1,000 tokens), writes as well. It holds the protect rules,
the owner's five house rules, the core voice rules and a short list of tells to cut, with new examples. Its last line
sends the writer to `SKILL.md` for long documents and rewrites.

The coordinator added two questions. Does Claude follow the skill's general advice with no skill loaded? And how do
the skills do when the agent drafts from scratch, which the always-on use needs and rounds 1 to 3 never measured?

**Rules fixed before any result.**

- Adopt `RULES.md` as the always-on import only if (1) its Opus-run mean, averaged over both judges, is within 1.0
  point of the full skill's, (2) it fails the fact gate no more often than the full skill, and (3) its `check.py`
  hit count is no higher than the full skill's. Otherwise keep importing `SKILL.md`.
- The claim "Claude already follows the general advice" holds only if the no-skill drafts (1) have a mechanical-tell
  total within 10% of the full skill's (em dashes, stock phrases, hedges, bold-label items, chatbot residue, trailing
  participles, from `tells.py`), (2) have no more `check.py` hits, and (3) score within 0.25 of the full skill on the
  judged D7 (AI tells).

**Method.**

- Every arm ran as a clean `claude -p` from an empty folder outside the repo, with `--setting-sources ""` and
  `--tools ""`. No `CLAUDE.md`, `AGENTS.md` or memory file loaded, and the arm could read no file. A test question
  in that folder confirmed both. The skill text went into the prompt. `round-4/skills/prompts/` holds each arm's
  exact prompt, `round-4/skills/runs/` the raw replies with the model id, and `round-4/scripts/run_arms.sh` the
  command. Each arm ran on `claude-opus-5-5`, except one `RULES.md` arm on `claude-sonnet-5-5`.
- **Rewrite test.** Round 3's nine passages plus three held-out passages that no round had used: the goal and root
  cause of the slow-page report (P10, issue #235), the "What changed" section of the tab-list report (P11, #350), and
  the A2 failure section of the lane-A2 report (P12). Six arms: the full skill twice, `RULES.md` twice, `RULES.md` on
  Sonnet once, and a no-skill control. `blind.py` added the original, for seven versions per passage.
- **Drafting test.** Four tasks built from repo material (`round-4/drafting/passages.md`): a PR body for the
  range-thumb fix (PR #373) from its commits and diff summary; a reply to the owner from loop-5 notes; an issue body
  from a code-review finding (RV350-1) and its reproduction; and the "Proof" section of a report from the lane-A2 raw
  output. Six arms: no skill, `RULES.md` and the full skill, two runs each. `round-4/scripts/blind_drafts.py` is
  `blind.py` with the original left out, since the material is no candidate. The rubric copy reads Gate G as "adds
  nothing beyond the provided facts".
- Two judges per test, Opus 5.5 and Fable, each a separate agent that read only the rubric and the packet.

**Rewrite results.**

| version | mean | Opus judge | Fable judge | held-out (P10–P12) | gate fails | best picks (of 24) | `check.py` hits | mean of passing scores |
|---|---|---|---|---|---|---|---|---|
| rules, run B | **93.5** | 92.8 | 94.3 | 94.7 | 0/24 | 2 | 1 | 93.5 |
| rules on Sonnet | 92.7 | 91.6 | 93.8 | 93.0 | 0/24 | 1 | 7 | 92.7 |
| full skill, run B | 90.0 | 89.6 | 90.3 | **98.0** | 2/24 | **12** | 2 | **98.1** |
| original | 86.1 | 85.0 | 87.2 | 89.5 | 0/24 | 0 | 23 | 86.1 |
| no-skill control | 85.6 | 85.3 | 85.9 | 83.8 | 0/24 | 1 | 23 | 85.6 |
| full skill, run A | 84.1 | 80.1 | 88.1 | 97.3 | 3/24 | 7 | 8 | 96.1 |
| rules, run A | 84.0 | 85.0 | 82.9 | 93.3 | 2/24 | 1 | 1 | 91.6 |

A gate fail scores 0, so the mean column counts it. The last column averages only the scores that passed the gate.

**The decision: adopt `RULES.md`.** All three conditions hold.

1. Over the two Opus runs, `RULES.md` averaged 88.8 and the full skill 87.1. `RULES.md` scored 1.7 points higher.
   The condition guards against a drop, so a higher score meets it.
2. `RULES.md` failed the gate twice, on one passage under both judges (P9: it called the round labels "rf1" and
   "rf2" fix waves). The full skill failed five times on three passages: "can reason about" became "can work out"
   (P1, both judges), a purpose line became the claim "abx lets…" (P3, one judge), and one run dropped "is right"
   from the verdict on the inner shape (P4, both judges).
3. `check.py` found 2 hits in the two `RULES.md` runs and 10 in the two full-skill runs.

The full skill still writes better text when it passes the gate. Its passing scores average 97.1 against 92.6 for
`RULES.md`, it took 19 of the 24 best picks, and it led on the held-out passages, 97.7 against 94.0. It also led on
D3 (clarity, 4.71 against 4.19) and D7 (AI tells, 4.83 against 4.31). `RULES.md` won the decision on fidelity and on
the house-rule checker. Round 3 found single gate calls noisy, and each gate fail here turns on a word or a short
phrase. In practice `RULES.md` loads in every context, and its last line sends long documents and rewrites
to `SKILL.md`.

The dropped "is right" may come from the stacked-verdict example added after round 3 ("It is right, and it handled
every request" becomes "It handled every request, so keep it."). That example has the same shape as the owner's P4
sentence. This link is an inference: the other full-skill run kept "is right".

`RULES.md` on Sonnet scored 92.7 with no gate fail, and kept 70% of sentences word for word against 34% to 39% for
the Opus runs (`round-4/voice.json`). The full skill has not been run on Sonnet.

**Drafting results.**

| version | mean | Opus judge | Fable judge | gate fails (of 8) | mean with the P3 path fails passed | mean of passing scores | D7 | `check.py` hits | mechanical tells |
|---|---|---|---|---|---|---|---|---|---|
| full skill, run A | 66.8 | 68.5 | 65.0 | 2 | 78.6 | 89.0 | 4.62 | 8 | 4 |
| rules, run A | 55.0 | 44.5 | 65.5 | 3 | 78.2 | 88.0 | 4.50 | 1 | 4 |
| full skill, run B | 54.9 | 44.8 | 65.0 | 3 | 79.4 | 87.8 | 4.50 | 9 | 4 |
| no skill, run A | 51.4 | 43.8 | 59.0 | 3 | 51.4 | 82.2 | 4.25 | 15 | 4 |
| rules, run B | 38.5 | 38.2 | 38.8 | 4 | 60.2 | 77.0 | 4.12 | 1 | 8 |
| no skill, run B | 37.8 | 38.8 | 36.8 | 4 | 37.8 | 75.5 | 3.75 | 17 | 5 |

- The judges failed 19 of 48 judgments (24 drafts, two judges). Eight of the fails come from how the packet was built: on the issue task (P3),
  four drafts cite the finding's file, `evidence/issues/350-tabs-list/r1-review/verdict.json`. The writers saw that
  path in the task's `Source:` line, and `blind.py` strips that line from the judge packet. The "P3 path fails
  passed" column scores those eight drafts on their recorded dimensions. One full-skill draft also wrote "never
  reports a false success" for "reports no false success", and it stays failed.
- The other fails are inferences: a test file named for tests the material doesn't place (no-skill, both runs), port
  9335 called a CDP port (no skill and `RULES.md`, one run each), "passed all checks" when 6 checks were not exercised
  (three drafts), and "no port clash" stated as the finding under review (two drafts).
- With the path fails passed, the full skill and `RULES.md` run A tie near 78 to 79. The no-skill runs stay lowest.

**The claim test fails on all three conditions.**

| condition | no skill (2 runs) | full skill (2 runs) | holds? |
|---|---|---|---|
| mechanical tells within 10% | 9 | 8 (no skill is 12.5% higher) | no |
| `check.py` hits no higher | 32 | 17 | no |
| D7 within 0.25 | 4.00 | 4.56 (gap 0.56) | no |

`tells.py` overcounts both sides: its stock-phrase pattern `unlock\w*` matches "unlocked screen" (2 hits with no
skill, 3 with the full skill), and the one em dash fills an empty table cell. Without those, the counts are 6 and 5,
all of them bold-label items, so the no-skill drafts still have 20% more.

The no-skill drafts produced these tells, and `RULES.md` keeps a rule for each:

- **Bare issue numbers as subjects.** The reply to the owner lists "#197: SKILL.md act-command list checked against
  the parser (PR #367)" and writes "#235 merged with 9 focus and frontmost checks not exercised". The two runs have
  14 and 15 bare IDs in that reply.
- **"Instead of", copied from a commit message.** "`<input type=date role=spinbutton>` was pressed in its own box
  instead of its first part." (both runs)
- **Bold-label lists.** "**Press the thumb.**", "**Shared helper.**", "**Cropped thumbs (verifier V346-1).**" Every
  arm wrote some of these in the PR body, from 2 to 5 items.

The no-skill rewrite control tells the same story. It scored 85.6, below the untouched original (86.1), had the
lowest D7 of any version (3.42), and wrote 21 bold-label items where the source had 6. It kept all 23 of the
source's `check.py` hits, including "It is right, and it is the part that produced the 40 merges."

**Cost.** Measured from `claude -p` usage, against the control prompt of 7,884 tokens: the full skill added 5,230
tokens and `RULES.md` 1,007. Each figure includes about 40 tokens of wrapper text. Every arm cost between $0.11 and
$0.34.

## Round 5: the smallest input that makes Claude apply the rules when it drafts (2026-12-19)

The coordinator's brief carried two questions from the owner. How do you "activate" writing rules Claude already
knows? And does a small nudge of a line or two behave differently from detailed, specific rules? It added a third:
does thinking effort change the result? Round 5 measured all three on drafting from scratch, with round 4's four
tasks. After the first results the owner added three arms: rules a model writes from its own knowledge, and a
writer-reviewer repair loop with and without the house rules.

The brief sorts the rules into three classes, from a recall test in clean sessions that this round did not rerun.
Every result below is reported per class.

1. **House rules Claude does not know unprompted:** clefts, false choices, "X, not Y", "rather than", "instead of",
   and bare IDs as subject or object. Measured with `check.py`.
2. **General habits Claude knows and still produces:** bold-label list items, counted by `tells.py`, and scaffolding
   lead-ins that announce what follows ("Here's what changed:", "Three things matter:"), counted by a new script,
   `round-5/scripts/leadins.py`.
3. **General habits Claude avoids by default:** em dashes, stock phrases, hedges, chatbot residue and trailing
   participles, counted by `tells.py`.

**Readout rules.** They came in the coordinator's brief, before any call ran.

- An arm matches on a class when its count, summed over 8 drafts, is at most max(`RULES.md`'s, `SKILL.md`'s) + 2.
- For each class, name the smallest arm that matches, on Fable and on Opus.
- Call a low-against-high effort gap an effect only when it exceeds the gap between the two runs of the same cell.

**Arms.** Every arm got the same brief, which includes "Add nothing beyond the provided facts". The arms differ only
in the block of writing guidance.

| arm | guidance in the prompt | words | input tokens added |
|---|---|---|---|
| A0 | none: the brief only | 0 | 0 |
| A1 | generic nudge: "Write clear, plain prose with no AI-writing habits. Apply this to every piece." | 13 | 29 |
| A2 | named sources: follow the Google developer documentation style guide and avoid the signs of AI writing that Wikipedia lists | 22 | 47 |
| A3 | habit list: a header and six one-line rules with no worked examples (clefts, false choices, "X, not Y" forms, bare IDs, "No bold-label lists", "No lead-in sentences that announce what follows"). The cleft line names two phrases. | 72 | 139 |
| A4 | `RULES.md`, with examples | 455 | 1,015 |
| A5 | the full `SKILL.md` | 2,398 | 5,194 |
| A6 | self-review with no rules: a second clean call gets the tasks, the A0 draft and "Review each draft as a strict editor for AI-writing habits and unclear sentences." | second call | |
| A7 | checker loop with no rules: a second clean call gets the tasks, the A0 draft and `check.py`'s hit list, with "Fix these and change nothing else." | second call | |
| A8 | the A3 draft, then the A6 review call unchanged | second call | |
| A9 | rules the model wrote. One clean call per model answered "Write the rules a strict editor would apply so that a technical document (PR description, issue, report section, reply to a project owner) is clear on the first read and free of AI-writing habits. Rules only, each one line." The writer got that text unedited, wrapped as A4's is. | 686 (Fable), 524 (Opus) | 1,366, 1,178 |
| A10 | repair loop with the model's own rules. A reviewer call gets one task, its A0 draft and the A9 rules. It lists each violation with the quoted text and flags added or dropped facts, or answers "none". A writer call gets the task, the draft and the list, and repairs only those items. The loop ends at "none" or after 3 reviews. | 1 to 6 more calls per document | |
| A11 | A10 with A3's four house-rule lines appended to the reviewer's rules | 1 to 6 more calls per document | |

The token column is the difference in measured input tokens against A0 on run 1 (8,725 tokens on Fable, 7,367 on
Opus). A second call for A6, A7 or A8 cost about 11,600 to 12,600 input tokens and 4,500 to 6,200 output tokens.

**Method.**

- Each call ran as a clean `claude -p --setting-sources "" --tools ""` from an empty folder outside the repo, as in
  round 4. A test question in that folder confirmed that no `CLAUDE.md`, `AGENTS.md` or memory content loaded
  (`round-5/runs/clean-check/` holds a copy asked on Fable after the runs; the one asked before the first call was
  not saved). One call writes all four drafts, so a run is 4 drafts and a cell (2 runs) is 8.
- Fable (`claude-fable-5-2`) at the CLI's default effort ran all twelve arms. Fable at `--effort low` and
  `--effort high` ran A0, A1, A3 and A4. Opus (`claude-opus-5-5`) at the default effort ran A0, A1, A3, A4, A9 and
  A10. At most 6 calls ran at once. The 46 drafting and second calls cost $13.67, the 116 loop calls $14.51 and the
  2 rule-writing calls $0.09. `round-5/prompts/` holds each exact prompt and `round-5/runs/` each raw JSON reply with
  its usage and duration. Each loop call's prompt sits beside its reply.
- The loop arms start from the A0 drafts and run one loop per document, so each document has its own count of
  rounds and tokens. A repair follows every review that lists something. A document that reaches the cap therefore
  ends on a repair no reviewer saw. The reviewer was told to flag a dropped fact only when the stated reader needs
  it, because the brief lets the writer leave out material the reader does not need.
- The brief differs from round 4's in four places. It drops "You are one arm of a writing test" and "Use your own
  judgment about good technical writing". The hard rules "override any other guidance in this prompt" where round 4
  wrote "override the skill where they conflict". "Add no facts." became "Add nothing beyond the provided facts."
  Compare arms within this round.
- Two judge models, Opus and Fable, scored run 1 of every cell blind: the fact gate ("adds nothing beyond the
  provided facts"), D3 (clarity) and D7 (AI tells). The first 21 versions went into three packets of 9, 8 and 8, and
  the five versions of the added arms into a fourth packet of 7. Every packet holds the Fable-default A0 and A5
  drafts as anchors. Each judge model ran as one fresh agent per packet, eight agents in all. `round-5/keys/` holds
  the key, which no judge was pointed at.
- The packet shows each task exactly as the writers got it, `Source:` line included. Round 4's packet had stripped
  that line (`round-5/scripts/blind.py`).
- `round-5/scripts/tells.py` is a copy of the eval kit's script with two miscounts fixed: it no longer counts
  "unlocked screen" as a stock phrase or a dash that fills an empty table cell. All 51 uses of "unlocked" in the
  first 42 runs' drafts describe the screen or the test run.

**Counts per class.** Each cell gives the sum over 8 drafts, then run 1 + run 2. Bold marks an arm at or under the
match line.

Class 1, house rules (`check.py` hits):

| arm | Fable default | Fable low | Fable high | Opus default |
|---|---|---|---|---|
| A0 brief only | 36 (19+17) | 31 (17+14) | 31 (13+18) | 34 (18+16) |
| A1 generic nudge | 36 (18+18) | 36 (18+18) | 35 (17+18) | 30 (15+15) |
| A2 named sources | 36 (18+18) | not run | not run | not run |
| A3 habit list | **7 (5+2)** | 15 (5+10) | 5 (5+0) | **11 (5+6)** |
| A4 `RULES.md` | 8 (2+6) | 4 (3+1) | 2 (1+1) | 9 (2+7) |
| A5 `SKILL.md` | 7 (1+6) | not run | not run | not run |
| A6 A0 draft + self-review | 33 (20+13) | not run | not run | not run |
| A7 A0 draft + checker loop | **0 (0+0)** | not run | not run | not run |
| A8 A3 draft + self-review | 22 (12+10) | not run | not run | not run |
| A9 rules the model wrote | 30 (15+15) | not run | not run | 36 (20+16) |
| A10 A0 draft + repair loop, own rules | 35 (18+17) | not run | not run | 25 (11+14) |
| A11 A10 + house rules | **7 (4+3)** | not run | not run | not run |
| match line | 10 | 6 | 4 | 11 |

Class 2, habits Claude knows and still produces (bold-label items plus scaffolding lead-ins):

| arm | Fable default | Fable low | Fable high | Opus default |
|---|---|---|---|---|
| A0 brief only | 14 (8+6); bold labels 13, lead-ins 1 | 14 (8+6); 13, 1 | 9 (4+5); 8, 1 | 17 (1+16); 17, 0 |
| A1 generic nudge | **6 (3+3); 5, 1** | 8 (5+3); 5, 3 | **7 (1+6); 7, 0** | **8 (4+4); 4, 4** |
| A2 named sources | **7 (4+3); 5, 2** | not run | not run | not run |
| A3 habit list | **5 (3+2); 3, 2** | **2 (1+1); 1, 1** | **1 (0+1); 0, 1** | **2 (0+2); 0, 2** |
| A4 `RULES.md` | 2 (1+1); 0, 2 | 5 (1+4); 3, 2 | 6 (1+5); 5, 1 | 10 (5+5); 8, 2 |
| A5 `SKILL.md` | 6 (3+3); 6, 0 | not run | not run | not run |
| A6 A0 draft + self-review | **6 (6+0); 5, 1** | not run | not run | not run |
| A7 A0 draft + checker loop | 14 (8+6); 13, 1 | not run | not run | not run |
| A8 A3 draft + self-review | 10 (4+6); 6, 4 | not run | not run | not run |
| A9 rules the model wrote | **6 (1+5); 4, 2** | not run | not run | **4 (3+1); 0, 4** |
| A10 A0 draft + repair loop, own rules | **8 (6+2); 7, 1** | not run | not run | **1 (1+0); 0, 1** |
| A11 A10 + house rules | 12 (8+4); 7, 5 | not run | not run | not run |
| match line | 8 | 7 | 8 | 12 |

Class 3, habits Claude avoids by default: every cell is 0 (0+0), with one exception. One habit-list draft at low
effort put a spaced en dash after each of six timestamps ("01:23 – test checking…"), so that cell is 6 (6+0). The
match line is 2 in every column.

`SKILL.md` ran only at Fable's default effort, so the match lines in the other three columns rest on `RULES.md` alone.

**Judges, run 1 of each cell.** Each cell gives gate fails of 8 judgments (4 tasks, 2 judges), then mean D3 and mean
D7. The two anchors have 32 judgments, 8 in each of the four packets.

| arm | Fable default | Fable low | Fable high | Opus default |
|---|---|---|---|---|
| A0 brief only | 8/32; 3.81; 3.34 | 1/8; 4.00; 3.75 | 2/8; 4.00; 4.25 | 5/8; 3.75; 3.75 |
| A1 generic nudge | 2/8; 4.00; 3.75 | 0/8; 4.00; 4.25 | 0/8; 4.25; 3.88 | 4/8; 3.88; 3.62 |
| A2 named sources | 3/8; 4.25; 4.00 | not run | not run | not run |
| A3 habit list | 4/8; 4.25; 4.00 | 2/8; 4.00; 4.62 | 1/8; 4.25; 4.75 | 4/8; 3.88; 4.50 |
| A4 `RULES.md` | 2/8; 4.75; 4.38 | 2/8; 4.25; 3.88 | 0/8; 4.25; 4.38 | 1/8; 4.25; 3.88 |
| A5 `SKILL.md` | 5/32; 4.34; 4.12 | not run | not run | not run |
| A6 A0 draft + self-review | 0/8; 3.75; 4.12 | not run | not run | not run |
| A7 A0 draft + checker loop | 3/8; 4.62; 3.38 | not run | not run | not run |
| A8 A3 draft + self-review | 0/8; 3.88; 4.38 | not run | not run | not run |
| A9 rules the model wrote | 1/8; 3.75; 4.12 | not run | not run | 3/8; 3.50; 4.50 |
| A10 A0 draft + repair loop, own rules | 1/8; 3.88; 3.75 | not run | not run | 4/8; 3.75; 4.25 |
| A11 A10 + house rules | 1/8; 4.25; 4.12 | not run | not run | not run |

The anchors give the judging noise. The same A0 text failed the gate 3, 1, 3 and 1 times of 8 across the four
packets, and the same A5 text 2, 1, 1 and 1 times. Mean D3 for one text moved by up to 0.38 between packets and mean
D7 by up to 0.25. The two judge models agreed on the gate for 103 of 128 judged copies (the anchors count once per
packet). Only run 1 was judged, so these scores have no run-to-run spread.

**The smallest arm that matches.**

| class | Fable default | Opus default |
|---|---|---|
| 1, house rules | the habit list, A3: 7 against a line of 10 | the habit list, A3: 11 against a line of 11 |
| 2, known and still produced | the generic nudge, A1: 6 against 8 | the generic nudge, A1: 8 against 12 |
| 3, avoided by default | the brief alone, A0: 0 against 2 | the brief alone, A0: 0 against 2 |

- On class 1 the habit list misses the line at low effort (15 against 6) and at high effort (5 against 4). In those
  two columns no arm smaller than `RULES.md` matches.
- On class 2 the generic nudge also matches at high effort (7 against 8) and misses at low effort (8 against 7).
  The habit list matches in all four columns.
- The Opus class-2 result is weak. The two Opus runs with the brief alone wrote 1 and 16 bold-label items, a gap of
  15, and the nudge's gain there is 9.
- The added arms change none of these. The model's own rules match on class 2 with 686 and 524 words. The loop with
  house rules matches on class 1 at about 13 times the habit list's tokens per document.

**Nudge against detail, class by class** (Fable default unless stated).

- **Class 1: a nudge does nothing, and six plain lines do as much as the long files.** The generic nudge and the
  named sources both scored 36, the same as the brief alone, and their two runs were identical (18 and 18). The
  habit list scored 7 (runs 5 and 2), `RULES.md` 8 (2 and 6) and `SKILL.md` 7 (1 and 6). The three differ by less than
  their run-to-run gaps of 3, 4 and 5. On Opus the nudge scored 30 against 34, and the habit list 11 against 9 for
  `RULES.md`.
- **Class 2, bold labels: a nudge removes most of them, and naming the habit removes a few more.** Bold-label
  items fell from 13 with the brief alone (runs 7 and 6) to 5 with either nudge (3 and 2). The habit list's line "No
  bold-label lists" left 3, 1, 0 and 0 across the four columns, and the nudge left 5, 5, 7 and 4. `RULES.md` left
  0, 3, 5 and 8 by `tells.py`'s count, which skips a bold label over 40 characters. With every bold-led item counted
  it left 8, 8, 5 and 8, against 7, 7, 10 and 8 for the nudge. `SKILL.md` left 6 (7 with every item counted). On the
  full count `RULES.md` shows no gain over the nudge in three columns of four, and at high effort it left 5 against
  10. The likely cause is an inference: `RULES.md` cuts only
  "bold labels that repeat their line", `SKILL.md` allows a bold lead-in "when it adds a term", and a qualified rule
  gets followed less than a flat one.
- **Class 2, lead-ins: too few to compare.** The brief alone wrote 1 scaffolding lead-in in 8 drafts, and every arm
  wrote between 0 and 5. The habit list's lead-in line shows no effect (2 against 1).
- **Class 3: nothing to activate.** The brief alone wrote none of these tells in 32 drafts across the four columns.
- **Judged scores.** D7 rose from 3.34 with the brief alone to 3.75 with the nudge, 4.00 with the named sources and
  the habit list, 4.12 with `SKILL.md` and 4.38 with `RULES.md`. `RULES.md` leads the habit list on D3 in three
  columns and ties in one (4.75, 4.25, 4.25 and 4.25 against 4.25, 4.00, 4.25 and 3.88). The habit list leads on D7
  in three columns of four (4.00, 4.62, 4.75 and 4.50 against 4.38, 3.88, 4.38 and 3.88). Five of those eight gaps
  are within 0.38. Three are larger: `RULES.md`'s D3 lead at Fable default (0.50) and the habit list's D7 leads at low
  effort and on Opus (0.75 and 0.62).
- **Fact-gate fails.** Gate fails do not separate the arms on Fable. The brief alone failed 8 of 32 judgments (1 to
  3 of 8 per packet), the nudge 2 of 8, the named sources 3 of 8, the habit list 4 of 8, `RULES.md` 2 of 8 and
  `SKILL.md` 5 of 32. On Opus `RULES.md` failed 1 of 8, against 5, 4 and 4 for the brief alone, the nudge and the
  habit list. 30 of the 59 fails are on the PR body. The most common reason is an inference several arms share: a
  test file called "new" where the diff shows `195 +`. Three more reasons follow with 5 or 6 fails each: "with a
  fake Chrome" stretched over every test, the command name `abx tabs` where the material has `cmd_tabs`, and, in
  packet 4 only, a reply that assigns the unlocked run to the owner. One invention belongs to one arm: "six fixes"
  for six merges that include a test and two features appears only in two `RULES.md` drafts, and both judges failed
  it each time. `RULES.md`'s ID example reads "The fix for blank invoice PDFs is merged (#412)". The link to that
  example is an inference.

**Review steps with no rules.**

- **Self-review (A6) left the house-rule hits.** Its drafts had 33 `check.py` hits against 36 before the review.
  It cut the bold-label items from 7 to 5 in one run and from 6 to 0 in the other. Judged D7 rose from 3.34 to 4.12
  and D3 stayed level (3.81 to 3.75).
- **Self-review undid the house rules (A8).** Given the habit-list draft and no rules, the reviewer raised the
  `check.py` count from 7 to 22 and the class-2 count from 5 to 10. It turned "Nits deferred at merge are filed as
  issues #370 and #371…" back into the notes' list, "- #313: three nits and the browser proof, now #370 and #371",
  and restored "instead of" from the commit message. This rests on one arm with two runs.
- **Both self-review arms passed the gate 8 times of 8.** The review call repeats "Add nothing beyond the provided
  facts" and the reviewer reads the material again. That this caused the clean gate is an inference. Three versions
  with no review also scored 0 of 8 (the nudge at low and high effort, `RULES.md` at high effort).
- **The checker loop (A7) cleared every hit.** The count went from 36 to 0 and judged D3 from 3.81 to 4.62. D7
  was 3.38 against 3.34, and 6 of the 8 judge notes on that version cite bold labels. All 13 bold-label items
  stayed. The hit list names the checker's three categories, so this arm carries a trace of the rules.

**Rules the model wrote (A9).** Neither model's rules hold a house rule in full, and each asks for a named actor.

| `RULES.md` rule | Fable's rules, 686 words | Opus's rules, 524 words |
|---|---|---|
| Add no facts | part: "Confirm every claim against the code, logs, or output" | lacks |
| Keep every fact | lacks | lacks |
| Name only actors the source names | lacks, and asks for "a named actor" | lacks, and says "name the actor" |
| Copy each ID exactly | lacks | part: "never paraphrase" code identifiers |
| No clefts | lacks | lacks |
| No "not X but Y" in any form | part: the denial form only ("this isn't just X, it's Y") | part: "not just X, but Y" and "it's not X, it's Y" |
| No false choices | lacks | lacks |
| Plain description first | part: "Don't use labels you coined during the work" | lacks |
| IDs secondary | lacks | lacks |
| Actor first, with a real verb | has | has |
| Verbs in place of nouns | lacks | lacks |
| Point first | has | has |
| One idea per sentence, present tense, "you" | part: one idea per paragraph, present tense | part: "one claim per sentence where possible", present tense |
| Em dashes as connectors | has | part: allows one dash pair per paragraph |
| Closing sentences that restate | has | has |
| Run-ups | has | has |
| Stock AI words | has | has |
| Bold labels | part: "Don't bold phrases for emphasis" | has: "No bolded lead-in on every bullet" |
| Counting lead-ins | part: "Delete any sentence that announces what the next sentence will say" | lacks |

Of `RULES.md`'s 19 rules, Fable's text has 6, has part of 6 and lacks 7. Opus's has 6, has part of 4 and lacks 9.
Neither holds any of the five house rules in full, and each lacks three of the four protect rules.

Of the rules only `SKILL.md` holds, both texts have these: one name per thing, cut a sentence that could sit in
another document or name the specific thing, no forced triads, no filler or intensifiers, no self-answered or
rhetorical questions, one hedge per claim, no chatbot residue, no emoji or decorative headings, and code font. Both
lack these: pick the mode first, weak copulas, pointer words ("it", "this"), abstract metaphor nouns, "-ing" tails,
vague attribution, writing about the document, the serial comma, dates and Latin abbreviations, inclusive terms,
matching the file's conventions, and the side-by-side check against the source.

Both texts add rules neither file has: say what was tested and what was assumed, and report failures and skipped
steps plainly. Fable's adds "Give the cause of a problem, not only its symptom, or say the cause is unknown" and
"Cut 10% of the words". Opus's adds a section on tone toward a project owner. Each text breaks the house rules it
lacks: Fable's uses "instead of" three times and Opus's twice.

- **A9 against `RULES.md`: the model's own rules do the general job and miss the house rules.** On class 1 they
  scored 30 on Fable and 36 on Opus, against 8 and 9 for `RULES.md` and 36 and 34 for the brief alone. On class 2
  they scored 6 and 4 against 2 and 10, and with every bold-led item counted 10 and 4 against 10 and 10. Judged D3
  is lower than `RULES.md`'s by 1.00 on Fable and 0.75 on Opus (3.75 and 3.50 against 4.75 and 4.25). D3 counts bare
  IDs, so the class-1 gap is the likely cause (an inference). D7 is 4.12 against 4.38 on Fable and 4.50 against 3.88
  on Opus. Gate fails are 1 of 8 against 2 of 8 on Fable and 3 of 8 against 1 of 8 on Opus. The added arms were
  judged in the fourth packet, where the Opus judge was stricter than in the others and each anchor failed 1 of 8,
  so their gate counts compare loosely with arms judged in other packets.

**The repair loop (A10, A11).**

| | Fable A10 | Fable A11 | Opus A10 |
|---|---|---|---|
| documents (4 tasks, 2 runs) | 8 | 8 | 8 |
| reviewer answered "none" at review 1, 2, 3 | 2, 2, 1 | 1, 1, 2 | 0, 0, 1 |
| hit the cap of 3 reviews | 3 | 4 | 7 |
| mean review rounds | 2.25 | 2.62 | 3.00 |
| problems listed at review 1, 2, 3 | 49, 18, 22 | 73, 43, 18 | 95, 68, 52 |
| class 1 / class 2 counts: A0 draft | 36 / 14 | 36 / 14 | 34 / 17 |
| after repair 1 | 36 / 8 | 28 / 10 | 42 / 3 |
| after repair 2 | 36 / 8 | 10 / 11 | 35 / 2 |
| final | 35 / 8 | 7 / 12 | 25 / 1 |
| words in the 8 documents: A0 draft, then final | 1,756, 2,059 | 1,756, 2,230 | 1,557, 2,152 |
| gate fails on the final version, run 1 | 1 of 8 | 1 of 8 | 4 of 8 |

Class 3 stayed at 0 in every round. A count after a round uses each document's latest version at that round.

- **14 of the 24 documents hit the cap.** Both runs of the PR body hit it in all three loops. The Fable reviewer
  passed the proof section at the first review in both A10 runs. The Opus reviewer answered "none" once in 24
  reviews.
- **The reviewer keeps finding problems.** On Fable's A10 the list grew from 18 items at the second review to 22 at
  the third. In the other two loops it shrank (43 to 18, and 68 to 52) and still did not reach "none" for most
  documents. A likely cause, as an inference: each repair gives the reviewer new text to object to.
- **The documents grow.** The final texts are 17%, 27% and 38% longer than the A0 drafts.
- **A6 against A10, on Fable: explicit rules and repeated rounds add nothing over one self-review pass.** The loop
  ended with 35 class-1 hits against 33 for self-review, 8 class-2 hits against 6, D3 3.88 against 3.75, D7 3.75
  against 4.12 and 1 gate fail of 8 against 0. Fable's own rules hold no house rule in full, which likely explains
  the class-1 result (an inference). On Opus, which has no self-review arm to compare, the loop cut class 1 from 34
  to 25 and class 2 from 17 to 1.
- **A10 against A11, on Fable: the four house-rule lines made the difference on class 1.** With them the reviewer
  brought the class-1 count from 36 to 7, the habit list's own score. This rests on one cell with two runs. D3 rose
  from 3.88 to 4.25 and D7 from 3.75 to 4.12. The class-2 count ended higher (12 against 8), because the repairs
  wrote 5 scaffolding lead-ins where the draft had 1.
- **The reviewer's own rules pull against the protect rules.** By keyword, 18 of the 89 items the Fable A10 reviewer
  listed cite the active-voice rule, and 28 say the draft adds or drops something. The notes say the lane A2
  measures are "not computed yet for loop 5" and name no one. None of the six starting drafts named an actor there,
  and all six final replies wrote "I" ("I haven't computed…" in four). Neither judge failed it in the three judged
  versions, and 10 of the 40 single-call replies wrote it with no reviewer. On Opus the loop added "The FAIL lines in
  `integration-a2.txt` would settle it", which both judges failed. Opus's rules ask the writer to state an
  uncertainty "with what would resolve it". The link to that rule is an inference.

**Tokens per finished document, every call counted.** A single-call arm writes four documents per call, so each
document takes a quarter of the call. The CLI's own system prompt takes about 4,500 input tokens of every clean
Fable call (4,527 for a two-line question) and about 3,100 of every Opus call (3,184 for the one-line rule-writing
prompt).

| arm | calls for 8 documents | input tokens per document | output tokens per document | total |
|---|---|---|---|---|
| Fable A0 brief only | 2 | 2,181 | 1,212 | 3,393 |
| Fable A3 habit list | 2 | 2,216 | 1,776 | 3,992 |
| Fable A4 `RULES.md` | 2 | 2,435 | 1,623 | 4,058 |
| Fable A5 `SKILL.md` | 2 | 3,480 | 1,624 | 5,104 |
| Fable A9 rules the model wrote | 2 | 2,523 | 1,575 | 4,098 |
| Fable A6 self-review | 4 | 5,107 | 2,439 | 7,546 |
| Fable A7 checker loop | 4 | 5,302 | 2,384 | 7,686 |
| Fable A10 repair loop | 33 | 31,536 | 11,084 | 42,620 |
| Fable A11 repair loop + house rules | 40 | 38,362 | 13,922 | 52,284 |
| Opus A0 brief only | 2 | 1,842 | 1,009 | 2,851 |
| Opus A4 `RULES.md` | 2 | 2,096 | 1,459 | 3,555 |
| Opus A10 repair loop | 49 | 37,702 | 12,300 | 50,002 |

`RULES.md` costs about 1,000 tokens per context (1,007 in round 4, 1,015 here) and `SKILL.md` about 5,200 (5,230 and
5,194). The repair loop costs about 39,000 tokens more per document than the brief alone on Fable, and about 47,000
on Opus. The loop with house rules reaches the habit list's class-1 score at 13 times the habit list's tokens per
document (52,284 against 3,992).

**Effort on Fable, low against high.** Sums over 8 drafts, with run 1 + run 2.

| arm | class | low | high | gap | largest run-to-run gap | effect? |
|---|---|---|---|---|---|---|
| A0 brief only | 1 | 31 (17+14) | 31 (13+18) | 0 | 5 | no |
| A0 brief only | 2 | 14 (8+6) | 9 (4+5) | 5 | 2 | yes |
| A1 generic nudge | 1 | 36 (18+18) | 35 (17+18) | 1 | 1 | no |
| A1 generic nudge | 2 | 8 (5+3) | 7 (1+6) | 1 | 5 | no |
| A3 habit list | 1 | 15 (5+10) | 5 (5+0) | 10 | 5 | yes |
| A3 habit list | 2 | 2 (1+1) | 1 (0+1) | 1 | 1 | no |
| A3 habit list | 3 | 6 (6+0) | 0 (0+0) | 6 | 6 | no |
| A4 `RULES.md` | 1 | 4 (3+1) | 2 (1+1) | 2 | 2 | no |
| A4 `RULES.md` | 2 | 5 (1+4) | 6 (1+5) | 1 | 4 | no |

Class 3 is 0 at both levels for A0, A1 and A4.

| arm | output tokens per run, low | high | thinking tokens per run, low | high | seconds per run, low | high |
|---|---|---|---|---|---|---|
| A0 | 5,170 | 11,033 | 2,293 | 8,065 | 47 | 101 |
| A1 | 4,854 | 12,118 | 2,014 | 9,075 | 43 | 112 |
| A3 | 5,120 | 12,227 | 2,355 | 9,412 | 45 | 113 |
| A4 | 6,168 | 14,218 | 2,858 | 10,910 | 55 | 127 |

- High effort cost 2.1 to 2.5 times the output tokens and showed an effect in 2 of 12 arm-and-class pairs. With the
  brief alone it wrote fewer bold labels (8 against 13). With the habit list it wrote fewer bare IDs (5 against 15).
- The habit-list effect is fragile. The rule compares a gap between two 8-draft sums with a gap between two 4-draft
  runs. Per run the means are 7.5 and 2.5, a gap of 5 that equals the run-to-run gap, and run 1 scored 5 at both
  levels.
- Effort did not teach the house rules. With the brief alone the `check.py` count was 31 at both levels.
- The CLI does not report its default effort. Default first-draft runs used 1,931 to 5,154 thinking tokens and low
  runs 1,508 to 3,213, so on Fable the default sits near low. This is an inference from token counts.

**What a nudge fixed and what it left** (Fable default, run 1, the brief alone against the generic nudge).

1. Fixed, in the proof section: the brief alone wrote "- **Port clash:** `grep "SETUP ERROR"` over the three
   integration files finds 0 lines." The nudge wrote the same item with no label, under a "Ports" heading. Left, in
   the PR body: the nudge still wrote "- **Press point.** The point now comes from the thumb's box".
2. Left: bare issue numbers. The brief alone wrote "#235 merged with 9 focus and frontmost checks not exercised".
   The nudge wrote "**What I need:** #235 merged unproven." The habit list wrote "the slow-site fix (PR #333) is
   merged but unproven."
3. Left: "instead of", copied from a commit message. The brief alone, the generic nudge and the self-review all
   wrote "`<input type=date role=spinbutton>` was pressed in its box instead of its first part." The habit list
   wrote "was pressed in its own box when the press belonged in its first part."

**Answers.** Each rests on four tasks and two runs per cell.

- To activate a habit Claude already knows, name it in one flat line. A generic nudge removed 8 of 13 bold labels
  and the flat line 10 of 13. This generalises from one habit: the other named habit, lead-ins, was too rare to test.
- A nudge and detailed rules behave differently by class. For the house rules a nudge has no effect, and a one-line
  rule per habit works as well as `RULES.md` and `SKILL.md` at default effort. For bold labels a nudge works, and
  `RULES.md` shows no gain over it in three columns of four once every bold-led item is counted. For habits Claude
  already avoids, no input is needed.
- Effort changes little. High effort passed the effect rule on 2 of 12 measures at more than twice the output
  tokens.
- Rules a model writes for itself cover the general habits and none of the house rules in full.
- A repair loop adds cost and length. On Fable its gain on the house rules came with the four house-rule lines. On
  Opus the loop with the model's own rules alone cut the count from 34 to 25.

**Recommendations** (this round edited no rules file).

1. Keep `RULES.md` as the always-on import. The house rules need written rules, and `RULES.md` had the fewest
   `check.py` hits at low and high effort and the highest D3 in three columns, with a tie in the fourth.
2. Replace "bold labels that repeat their line" in `RULES.md` with a flat line such as "No bold-label lists", and
   test it. With every bold-led item counted, the flat line left 3, 2, 0 and 0 and `RULES.md` left 8, 8, 5 and 8.
3. Consider cutting the class-3 words from `RULES.md` for drafting ("Em dashes as connectors", "stock AI words").
   One draft wrote any of them (six en dashes after timestamps). Rewrites of older text may still need
   them, and this round did not test rewrites.
4. Give any review pass the house rules. A review with no rules raised the habit-list draft's count from 7 to 22,
   and on Fable a loop whose reviewer had only the model's own rules ended with 35 hits against 36.
5. Use the checker loop where prose is posted: run `check.py` on the draft and fix the hits. It cleared all 36 hits
   in one extra call.
6. Leave effort at the default for writing tasks.
7. Do not replace `RULES.md` with rules the model writes, and do not adopt the repair loop. The model's rules scored
   30 and 36 on the house rules. The loops cost 13 to 18 times the tokens of the brief alone per document. Only the
   loop with the house-rule lines reached the score the habit list gives in one call.

**What went wrong.**

- **The first lead-in pattern missed half the lead-ins.** It was written on the round-4 drafts and frozen before the
  counts. It matched a number only before a noun from a fixed list. A hand check of all 93 distinct colon lead-ins
  in the first 42 runs (159 occurrences), read with no arm names, found it right on 15 of 15 occurrences and blind
  to 17 of 32 ("with two effects:", "these settings:", "The measures are:"). Version 2 matches any number word and
  any "these". It agrees with the hand labels on all 93, which it was built from, and with a hand reading of the 34
  round-4 candidates (7 of 7). The drafts of the three added arms were counted with version 2 and not hand-checked.
  `round-5/scripts/leadins_v1.py`, `round-5/results/leadin-hand-labels.json` and
  `round-5/results/leadin-hand-labels-round4.json` keep the record.
- **`tells.py` counts a bold label only up to 40 characters.** `RULES.md`'s 0 bold-label items at Fable default
  hides 8 bold-led items with longer labels ("**The press point comes from the thumb's box.**"). With every bold-led
  item counted, the Fable-default class-2 sums are 16, 8, 8, 5, 10 and 7 for A0 to A5, the match line is 12, and the
  same arms match, plus A11 at 12 against 12. In the effort columns the full count flips the nudge: it matches at
  low effort (10 against 12) and misses at high effort (10 against 8). `round-5/results/tables.md` has the
  cross-check for every column.
- **Class 1 measured bare IDs and little else.** `check.py` found no cleft in the first 168 drafts. Its "not X" hits
  there are one "instead of" per run, copied from a commit message. No script detects a false choice. 382 of the
  428 hits in those drafts sit in the reply to the owner. This round says nothing about clefts or false choices.
- **Class 3 has no base rate.** Every arm matches because the brief alone wrote none of these tells.
- **Gate strictness varied by judge agent.** In the fourth packet the Opus judge failed 11 of 28 drafts and the
  Fable judge 1. Six of the Opus fails say the reply assigns the unlocked run to the owner, a reason no earlier
  judge used, and it failed both anchors on it. The three added arms were all judged in that packet.
- **Eight judge agents ran where the brief asked for two.** Each judge model got one fresh agent per packet, so that
  no agent saw an anchor twice.
- **The reading of A8 is mine.** Its review call carries no rules. A single review call that carries the habit list
  was not run.
- **The three added arms came after the first results.** The readout rules did not change.

## Round 6: three ideas round 5 left untested (2026-12-19)

Round 5 ended with three ideas it had no data for, and the owner approved testing them. Does a flat "No bold-label
lists." line in `RULES.md` remove more bold-led items than the phrase it replaces? Can the six one-line rules
replace `RULES.md` as the always-on text? Does one review pass that carries the six lines bring a draft written from
the brief alone up to `RULES.md`'s counts? Round 6 measured all three on Fable and on Opus with round 5's four
tasks, brief, clean-run method and scripts.

**Arms.** Each ran on Fable (`claude-fable-5-2`) and on Opus (`claude-opus-5-5`) at the CLI's default effort, with
2 runs of 4 drafts, so a cell has 8 drafts.

| arm | guidance |
|---|---|
| A0 | none: the brief only. Rerun as this round's control. |
| A3 | round 5's header and six one-line rules, text unchanged. Rerun. |
| A4 | `RULES.md` as it stands, wrapped as in round 5. Rerun. |
| B1 | a copy of `RULES.md` with the bold-label phrase replaced by the flat line. The diff is below. |
| B3 | this round's A0 draft, then one clean review call that gets the tasks, the draft, the instruction below and the six lines. One call reviews all four drafts of an A0 run. |

The prompts of A0, A3 and A4 are byte-for-byte the same files as round 5's (`cmp` on `round-6/prompts/` against
`round-5/prompts/`).

B1's diff against `RULES.md` (`round-6/arm-text/B1.diff`):

```diff
 Em dashes as connectors, closing sentences that restate, run-ups ("It's worth noting"), stock AI words (crucial,
-robust, leverage, seamless), bold labels that repeat their line, and counting lead-ins ("It needs three changes:").
+robust, leverage, seamless), and counting lead-ins ("It needs three changes:").
 
+No bold-label lists.
+
 Before you finish, read the source beside your text.
```

B3's instruction (`round-6/arm-text/B3-review-instruction.txt`): "Review each draft as a strict editor. Apply these
rules and fix every violation. Add nothing beyond the provided facts and drop no fact the reader needs. Output only
the final version of each draft." The six rule lines follow it.

**Readout rules.** They came in the coordinator's brief, before any call ran. Each is applied per model.

1. The flat line (B1 against A4, this round's 8 drafts). The swap is a gain when B1's bold-led items of any length
   are lower than A4's by more than the larger of the two cells' run-to-run gaps. It is safe when B1's class-1 sum
   is at most A4's + 2 and its gate fails are at most A4's + 1 of 8.
2. The six lines alone (A3 against A4, 16 drafts pooled over rounds 5 and 6). A3 is adequate when its class-1 and
   class-2 sums are each at most A4's + 4, its mean D3 across both rounds is within 0.38 of A4's, and its gate fails
   are at most A4's + 2 of 16 judgments.
3. The review pass (B3 against A4, this round's 8 drafts). B3 matches on a class when its sum is at most A4's + 2.

**Method.**

- Each call ran as a clean `claude -p --model <m> --setting-sources "" --tools "" --no-session-persistence
  --output-format json` from an empty folder outside the repo. A test question asked in that folder before the
  first call confirmed that no `CLAUDE.md`, `AGENTS.md` or memory content loaded
  (`round-6/runs/clean-check/answer-before.json`). At most 6 calls ran at once. No call failed, so nothing was
  retried (`round-6/runs/stage1.log`, `stage2.log`).
- 20 drafting and review calls ran: 16 first drafts and 4 reviews. They cost $4.73, and the test question $0.08.
  `round-6/prompts/` holds each exact prompt and `round-6/runs/` each raw JSON reply with its usage and duration.
- Class 1 is `check.py`'s hits. Class 2 is bold-led list items of any length plus scaffolding lead-ins
  (`round-5/scripts/leadins.py`, version 2). Round 5 summed `tells.py`'s bold count, which stops at 40 characters
  of bold, so that count is reported beside the new one. Class 3 is the five `tells.py` counts. A pooled cell adds
  round 5's two runs of the same arm and model, recounted with this round's script. The recount of the round-5
  drafts equals `round-5/results/cells.json` on every shared measure (`round-6/scripts/measure.py` asserts it).
- All 57 distinct lead-in candidates in the new drafts (80 occurrences) were hand-labelled from a shuffled list with
  no arm, cell or file name and no pattern verdict. The pattern agrees with the hand label on 56. It counts one
  sentence the hand label rejects: "The saved output does not show that these were port clashes:", in one Opus draft
  written from the brief alone. The tables keep the pattern's count (`round-6/results/leadin-hand-labels.json`).
- Two judge models, Opus and Fable, scored run 1 of every cell blind on the fact gate, D3 and D7. Packet 1 holds the
  five Fable versions and packet 2 the five Opus versions. Each packet also holds round 5's two anchors, the
  Fable-default A0 and A5 run-1 drafts, so each task has 7 candidates. Each judge model ran as one fresh agent per
  packet, four agents in all. Each agent got its own scratch folder with one packet and the rubric. The key stayed in
  `round-6/keys/`, which no judge was pointed at.

**Counts per class.** A round-6 cell gives the sum over 8 drafts, then run 1 + run 2. A pooled cell gives the sum
over 16 drafts, then round 5's two runs + round 6's two runs. B1 and B3 have no round-5 cell.

Class 1, house rules (`check.py` hits):

| arm | Fable round 6 | Fable pooled | Opus round 6 | Opus pooled |
|---|---|---|---|---|
| A0 brief only | 37 (19+18) | 73 (19+17+19+18) | 27 (13+14) | 61 (18+16+13+14) |
| A3 six lines | 19 (6+13) | 26 (5+2+6+13) | 8 (7+1) | 19 (5+6+7+1) |
| A4 `RULES.md` | 8 (6+2) | 16 (2+6+6+2) | 13 (7+6) | 22 (2+7+7+6) |
| B1 `RULES.md` with the flat line | 8 (7+1) | | 16 (7+9) | |
| B3 A0 draft + review with the six lines | 4 (3+1) | | 4 (4+0) | |

Every hit outside A0 is a bare ID. A0's hits include "not X" forms: 3 on Fable (5 pooled) and 2 on Opus (4 pooled).
`check.py` found no cleft in any draft.

Class 2, habits Claude knows and still produces (bold-led list items of any length plus scaffolding lead-ins; the
two parts follow the semicolon):

| arm | Fable round 6 | Fable pooled | Opus round 6 | Opus pooled |
|---|---|---|---|---|
| A0 brief only | 13 (4+9); 13, 0 | 29 (9+7+4+9); 28, 1 | 14 (9+5); 10, 4 | 34 (3+17+9+5); 30, 4 |
| A3 six lines | 6 (1+5); 4, 2 | 11 (3+2+1+5); 7, 4 | 4 (2+2); 0, 4 | 6 (0+2+2+2); 0, 6 |
| A4 `RULES.md` | 10 (5+5); 8, 2 | 20 (5+5+5+5); 16, 4 | 10 (5+5); 7, 3 | 20 (5+5+5+5); 15, 5 |
| B1 `RULES.md` with the flat line | 5 (4+1); 3, 2 | | 1 (0+1); 0, 1 | |
| B3 A0 draft + review with the six lines | 0 (0+0); 0, 0 | | 4 (2+2); 0, 4 | |

Bold-led list items alone, of any length and by `tells.py`'s 40-character count:

| arm | Fable round 6: any length, 40 characters | Fable pooled | Opus round 6 | Opus pooled |
|---|---|---|---|---|
| A0 brief only | 13 (4+9), 11 (3+8) | 28 (8+7+4+9), 24 (7+6+3+8) | 10 (7+3), 8 (7+1) | 30 (3+17+7+3), 25 (1+16+7+1) |
| A3 six lines | 4 (0+4), 4 (0+4) | 7 (3+0+0+4), 7 (3+0+0+4) | 0 (0+0), 0 (0+0) | 0, 0 |
| A4 `RULES.md` | 8 (4+4), 7 (3+4) | 16 (4+4+4+4), 7 (0+0+3+4) | 7 (4+3), 7 (4+3) | 15 (4+4+4+3), 15 (4+4+4+3) |
| B1 `RULES.md` with the flat line | 3 (3+0), 2 (2+0) | | 0 (0+0), 0 (0+0) | |
| B3 A0 draft + review with the six lines | 0 (0+0), 0 (0+0) | | 0 (0+0), 0 (0+0) | |

Class 3, habits Claude avoids by default: every cell is 0 (0+0), and every pooled cell is 0 (0+0+0+0).

**Judges, run 1 of each cell.** Each cell gives gate fails of the judgments, then mean D3 and mean D7. A round-6
cell has 8 judgments (4 tasks, 2 judges). A pooled cell adds round 5's judgments of the same arm and model: 8, or
32 for Fable A0, which was an anchor in all four round-5 packets.

| arm | Fable round 6 | Fable pooled | Opus round 6 | Opus pooled |
|---|---|---|---|---|
| A0 brief only | 2/8; 4.00; 3.75 | 10/40; 3.85; 3.42 | 3/8; 3.88; 3.38 | 8/16; 3.81; 3.56 |
| A3 six lines | 0/8; 4.38; 4.62 | 4/16; 4.31; 4.31 | 0/8; 4.25; 4.88 | 4/16; 4.06; 4.69 |
| A4 `RULES.md` | 2/8; 4.12; 4.00 | 4/16; 4.44; 4.19 | 3/8; 4.12; 4.12 | 4/16; 4.19; 4.00 |
| B1 `RULES.md` with the flat line | 0/8; 4.25; 4.38 | | 2/8; 4.50; 4.88 | |
| B3 A0 draft + review with the six lines | 0/8; 4.38; 4.62 | | 3/8; 4.25; 4.62 | |

The anchors give the judging noise. Each cell gives gate fails of 8 judgments, then mean D3 and mean D7 for the same
text.

| anchor | round 5 packet 1 | packet 2 | packet 3 | packet 4 | round 6 packet 1 | round 6 packet 2 |
|---|---|---|---|---|---|---|
| A0 brief only (round 5, Fable, run 1) | 3/8; 4.00; 3.38 | 1/8; 3.88; 3.25 | 3/8; 3.62; 3.38 | 1/8; 3.75; 3.38 | 0/8; 3.50; 3.25 | 2/8; 3.75; 3.38 |
| A5 `SKILL.md` (round 5, Fable, run 1) | 2/8; 4.38; 4.25 | 1/8; 4.38; 4.12 | 1/8; 4.38; 4.00 | 1/8; 4.25; 4.12 | 0/8; 4.25; 4.12 | 2/8; 4.50; 4.25 |

Across the six packets one text failed the gate 0 to 3 times of 8, its mean D3 moved by up to 0.50 and its mean D7
by up to 0.25. The packet-2 judges were stricter on the gate: they failed 15 of 56 judged copies, anchors included,
against 4 of 56 in packet 1. Packet 2 holds every Opus version, so gate counts compare within a model and loosely
across models. The two judge models agreed on the gate for 51 of 56 copies. Only run 1 was judged, so the round-6
scores have no run-to-run spread.

**Rule 1, the flat bold-label line: a gain on both models, safe on Fable, and one hit over the safety line on
Opus.**

| model | bold-led items: A4, B1 | drop | larger run-to-run gap | gain | class 1: A4, B1 | gate fails of 8: A4, B1 | safe |
|---|---|---|---|---|---|---|---|
| Fable | 8 (4+4), 3 (3+0) | 5 | 3 | yes | 8 (6+2), 8 (7+1) | 2, 0 | yes |
| Opus | 7 (4+3), 0 (0+0) | 7 | 1 | yes | 13 (7+6), 16 (7+9) | 3, 2 | no |

- With the flat line Fable wrote 3 bold-led items in 8 drafts, all in one PR body, and Opus wrote none. `RULES.md`
  wrote 4 or 3 in each of its eight runs across both rounds and both models.
- The Opus safety test fails on class 1 alone: 16 hits against a line of 15. The two B1 runs scored 7 and 9, and the
  four pooled Opus runs of `RULES.md` scored 2, 7, 7 and 6. The miss of 1 is smaller than either cell's spread.
- Judged D7 rose from 4.00 to 4.38 on Fable and from 4.12 to 4.88 on Opus. One text's D7 moved by up to 0.25 between
  packets.

**Rule 2, the six lines as the always-on text: adequate on Opus, and short of adequate on Fable.**

| model | class 1: A3, A4 | class 2: A3, A4 | mean D3: A3, A4 | gate fails of 16: A3, A4 | adequate |
|---|---|---|---|---|---|
| Fable | 26 (5+2+6+13), 16 (2+6+6+2): over A4 + 4 | 11 (3+2+1+5), 20 (5+5+5+5): within | 4.31, 4.44: within 0.38 | 4, 4: within | no |
| Opus | 19 (5+6+7+1), 22 (2+7+7+6): within | 6 (0+2+2+2), 20 (5+5+5+5): within | 4.06, 4.19: within 0.38 | 4, 4: within | yes |

- Fable fails on class 1: 26 hits against a line of 20. One draft holds 13 of the 26. That reply listed each merged
  change as "PR #367 for #197: a test checks…", and `check.py` counts both IDs in each of the six items. The four
  Fable runs with the six lines span 2 to 13, and the four with `RULES.md` span 2 to 6.
- On class 2 the six lines beat `RULES.md` on both models (11 against 20, and 6 against 20). With round 5's
  40-character sum the Fable pair is 11 and 11, and the test still passes.
- The six lines lead on pooled D7 on both models (4.31 against 4.19, and 4.69 against 4.00).

**Rule 3, the review pass with the six lines: it matches on every class, on both models.**

| model | class 1: B3, line | class 2: B3, line | class 3: B3, line |
|---|---|---|---|
| Fable | 4 (3+1), 10 | 0 (0+0), 12 | 0 (0+0), 2 |
| Opus | 4 (4+0), 15 | 4 (2+2), 12 | 0 (0+0), 2 |

- The review cut the A0 drafts' class-1 count from 37 to 4 on Fable and from 27 to 4 on Opus. It removed every
  bold-led item (13 and 10). On Opus the 4 scaffolding lead-ins stayed at 4.
- Against the other arms in the same packet, on Fable: 0 gate fails of 8, D3 4.38 and D7 4.62, the same three
  numbers as the six lines alone, against 2 of 8, 4.00 and 3.75 for the A0 draft and 2 of 8, 4.12 and 4.00 for
  `RULES.md`. On Opus: 3 of 8, 4.25 and 4.62, against 3 of 8, 3.88 and 3.38 for the A0 draft, 0 of 8, 4.25 and 4.88
  for the six lines and 3 of 8, 4.12 and 4.12 for `RULES.md`.
- The review kept the draft's added statements on Opus. The judges failed the Opus A0 draft for "`test_type.py`
  covers the date input with `role=spinbutton` on itself" (both judges) and "passed all 215 checks when run alone"
  (one judge). Both sentences are in the reviewed version, and the same judges failed them there. On Fable the
  review dropped the one sentence both judges had failed, "The fix is done when the repro prints that plain
  message…".
- The reviewed documents are close to the drafts in length: 1,866 words against 1,776 on Fable (+5.1%) and 1,584
  against 1,556 on Opus (+1.8%), by `tells.py`'s word count.

**Tokens per finished document, every call counted** (round 5's method: a call writes four documents, so each takes
a quarter of it; the review pass adds its A0 call to its review call).

| arm | calls for 8 documents | input tokens per document | output tokens per document | total |
|---|---|---|---|---|
| Fable A0 brief only | 2 | 2,185 | 1,396 | 3,581 |
| Fable A3 six lines | 2 | 2,220 | 1,610 | 3,830 |
| Fable A4 `RULES.md` | 2 | 2,439 | 1,889 | 4,328 |
| Fable B1 `RULES.md` with the flat line | 2 | 2,438 | 1,693 | 4,132 |
| Fable B3 A0 draft + review | 4 | 5,167 | 3,129 | 8,296 |
| Opus A0 brief only | 2 | 1,846 | 942 | 2,788 |
| Opus A3 six lines | 2 | 1,880 | 1,159 | 3,039 |
| Opus A4 `RULES.md` | 2 | 2,100 | 1,399 | 3,499 |
| Opus B1 `RULES.md` with the flat line | 2 | 2,099 | 1,390 | 3,489 |
| Opus B3 A0 draft + review | 4 | 4,418 | 2,324 | 6,742 |

The review pass costs 2.2 times the six lines' tokens per document on both models and 1.9 times `RULES.md`'s.

**Other results.**

- The lead-in line shows no effect again. On Opus the brief alone, the six lines and the review pass each wrote 4
  scaffolding lead-ins in 8 drafts. On Fable they wrote 0, 2 and 0.
- The brief alone repeated round 5 on Fable (37 class-1 hits against 36) and scored lower on Opus (27 against 34).

**Recommendations** (this round edited no rules file).

1. Make the B1 edit in `RULES.md`. With it Fable wrote 3 bold-led items where `RULES.md` wrote 8, and Opus wrote 0
   where `RULES.md` wrote 7. Both drops exceed the run-to-run gap. The safety rule passes on Fable and fails on Opus by one class-1 hit, inside the spread
   of the Opus runs. The owner decides whether that miss blocks the edit.
2. Keep `RULES.md` as the always-on text. The six lines alone miss the class-1 line on Fable (26 against 20).
3. Where prose is posted and a second call is affordable, a review call with the six lines is a tested option. It
   reached 4 class-1 hits and no bold-led items on both models at about twice the tokens per document. It does
   not check facts: on Opus the review kept two statements the judges had failed in the draft.
4. Treat the lead-in line as unproven. Two rounds show no effect.

**What went wrong.**

- **The brief expected 24 `claude -p` calls and the design needs 20.** Five arms, two models and two runs make 20:
  16 first drafts and 4 reviews. One more call asked the clean-session test question, so 21 ran.
- **The B1 edit changes more than the phrase.** The phrase sits inside a comma list, so the copy also moves "and" to
  the item before it and puts the flat line in its own paragraph. The diff above is the whole change.
- **The six lines went into the review call without their header.** A3's file opens with "Writing rules for every
  piece:". The review instruction already says "Apply these rules", so the six rule lines follow it directly. This
  was my choice.
- **The judges got round 5's copy of the rubric.** It is `eval/rubric.md` plus the two notes at the top that the
  judge prompt refers to. The brief named `eval/rubric.md`.
- **Rule 2's D3 margin is smaller than the judging noise measured this round.** The 0.38 came from round 5's four
  packets. With six packets one text's mean D3 moved by 0.50. The rule was applied as written, and both models
  pass that test.
- **Rule 1's safety test turned on one hit.** Opus B1 scored 16 against a line of 15. The rule was applied as
  written. That the bold-label line has no path to the bare-ID count is an inference.
- **One draft decides rule 2 on Fable.** Without its 13 hits the three other runs sum to 13. The rule was applied as
  written to all four runs.
- **The CLI's own prompt grew by 16 tokens between the rounds.** The same A0 prompt measured 8,725 input tokens on
  Fable in round 5 and 8,741 here (7,367 and 7,383 on Opus). That the CLI's system prompt changed is an inference.
  The pooled cells mix the two.
- **Each model's versions sat in one packet.** The packet-2 judges failed more copies, anchors included, so the
  Opus arms met stricter gate judges than the Fable arms.
- **The pooled Fable A0 judge cell is lopsided.** 32 of its 40 judgments are of one round-5 text.
- **Class 1 again measured bare IDs and little else, and class 3 again had no base rate.** `check.py` found no
  cleft, and no script detects a false choice.
- **Two cells tie exactly.** The Fable six-line draft and the Fable reviewed draft have the same gate fails, mean D3
  and mean D7. The per-task scores differ on two D7 judgments, so the tie is a coincidence of means.
- **The Agent tool reports no dollar cost for the judges.** It reported 98,278 to 103,458 tokens per judge agent.

Tables, the rule checks and per-call usage: `round-6/results/tables.md` and `round-6/results/readout.json`.

## Round 7: proof for the flat line and for a review pass (2026-12-20)

The owner approved two changes on condition of proof. The flat "No bold-label lists." line goes into `RULES.md` if
it causes no meaningful hit to accuracy. A review pass for posted prose (PR bodies, reports) is adopted if a judge
proves it gives uplift over what the repo already has. Round 7 built one script that runs and scores both proofs,
`round-7/scripts/prove.py`, and ran it. Claim 1 holds. Claim 2 is not proven. Under the original rule, three
versions of the review step each raised the judged score by 0.06 to 0.14 on both models, against the 0.25 the rule
requires. The coordinator then fixed a revised rule with a paired judge, and a fourth try on fresh drafts and two
held-out tasks passed it on Fable and missed it on Opus.

**Rerun the scoring.** This command makes no model call. It recomputes `round-7/results/tables.md`,
`verdict.json` and `judgments.json` from the saved replies and prints the verdict:

```sh
python3 evidence/writing-skill-bakeoff/round-7/scripts/prove.py --score-only
```

```text
CLAIM 1 (flat line costs no accuracy): pass. Gate fails pooled R 15/64, F 13/64; fable R 10/32, F 4/32; opus R 5/32, F 9/32; reasons only under F in 2+ drafts: 0
CLAIM 2 try 1, fable: (a) 4.609 - 4.531 = +0.078 (needs +0.25) FAIL; (b) 7 against 30 pass; (c) 1 against 4 + 4 of 32 pass; (d) 2.2x (limit 2.5x) pass: FAIL
CLAIM 2 try 1, opus: (a) 4.531 - 4.422 = +0.109 (needs +0.25) FAIL; (b) 14 against 26 pass; (c) 0 against 9 + 4 of 32 pass; (d) 2.1x (limit 2.5x) pass: FAIL
CLAIM 2 try 2, fable: (a) 4.281 - 4.219 = +0.062 (needs +0.25) FAIL; (b) 10 against 30 pass; (c) 0 against 6 + 4 of 32 pass; (d) 2.33x (limit 2.5x) pass: FAIL
CLAIM 2 try 2, opus: (a) 4.406 - 4.266 = +0.140 (needs +0.25) FAIL; (b) 5 against 26 pass; (c) 2 against 5 + 4 of 32 pass; (d) 2.25x (limit 2.5x) pass: FAIL
CLAIM 2 try 3, fable: (a) 4.547 - 4.406 = +0.141 (needs +0.25) FAIL; (b) 8 against 30 pass; (c) 3 against 7 + 4 of 32 pass; (d) 2.26x (limit 2.5x) pass: FAIL
CLAIM 2 try 3, opus: (a) 4.484 - 4.391 = +0.093 (needs +0.25) FAIL; (b) 6 against 26 pass; (c) 2 against 4 + 4 of 32 pass; (d) 2.14x (limit 2.5x) pass: FAIL
CLAIM 2 try 4, fresh drafts with review 1, fable: (a) 4.521 - 4.375 = +0.146 (needs +0.25) FAIL; (b) 6 against 16 pass; (c) 1 against 5 + 3 of 24 pass; (d) 2.09x (limit 2.5x) pass: FAIL
CLAIM 2 try 4, fresh drafts with review 1, opus: (a) 4.354 - 4.125 = +0.229 (needs +0.25) FAIL; (b) 10 against 25 pass; (c) 1 against 4 + 3 of 24 pass; (d) 2.1x (limit 2.5x) pass: FAIL
CLAIM 2 under the original rule (tries 1 to 3, rules a to d): NOT PROVEN (3 tries scored; passing tries: none)
CLAIM 2 TRY 4 REVISED RULE, fable: (p) 13 - 7 = +6 of 24 (needs +6; 4 ties) pass; (c2) gate fails 1 against 5 of 24 pass; (b) 6 against 16 pass; (d) 2.09x pass: pass
CLAIM 2 TRY 4 REVISED RULE, opus: (p) 9 - 6 = +3 of 24 (needs +6; 9 ties) FAIL; (c2) gate fails 1 against 4 of 24 pass; (b) 10 against 25 pass; (d) 2.1x pass: FAIL
CLAIM 2 under the revised rule (try 4, review v1 on fresh drafts): not proven
ANCHOR A0: mean of D3 and D7 spans 0.375 across 18 packets (MOVED by more than 0.25)
ANCHOR A5: mean of D3 and D7 spans 0.437 across 18 packets (MOVED by more than 0.25)
COST $42.93 over 115 saved replies, 13 of them failed attempts that were retried
```

**Arms.** Each ran on Fable (`claude-fable-5-2`) and on Opus (`claude-opus-5-5`) at the CLI's default effort, with
4 runs of round 6's 4 tasks, so an arm has 16 drafts per model.

| arm | what the writer gets |
|---|---|
| R | `RULES.md` as it stands. The prompt is round 6's A4 prompt, byte for byte. |
| F | `RULES.md` with the flat bold-label line. The prompt is round 6's B1 prompt, byte for byte. |
| FV | the F draft, then one clean review call. Each try has its own instruction, `round-7/arm-text/review-vN.txt`. |

**Decision rules.** They came in the coordinator's brief, before any call ran.

- Claim 1, F against R. Pooled over both models and both judges (64 judgments per arm), F's gate fails are at most
  R's + 6. On each model alone they are at most R's + 4 of 32. No fail reason that appears only under F occurs in 2
  or more F drafts.
- Claim 2, FV against F, on each model alone. (a) FV's mean of D3 and D7 over its 32 judgments is higher than F's by
  at least 0.25. (b) FV's class-1 plus class-2 count over 16 drafts is lower. (c) FV's gate fails are at most F's
  + 4 of 32. (d) FV's tokens per finished document are at most 2.5 times F's.
- A try is one version of the review step, run on the saved F drafts and judged in fresh packets beside them. A
  passing try needs a confirmation on fresh drafts and two held-out tasks before the claim counts as proven.

**Method.**

- `prove.py` builds each prompt, runs each call, counts, builds the blind packets, runs the judges, applies the
  rules and prints the verdict. It skips a call whose saved reply exists and validates, and it refuses to start a
  call once the saved replies' cost reaches $45.
- Each call ran as a clean `claude -p --model <m> --setting-sources "" --tools "" --no-session-persistence
  --output-format json` from an empty folder outside the repo. A test question asked there before the first call
  confirmed that no `CLAUDE.md`, `AGENTS.md` or memory content loaded (`round-7/runs/clean-check/`).
- The judges are clean calls too, one Opus and one Fable call per packet. Each gets round 6's judge prompt with the
  rubric and one packet inline, and replies in JSON, which the script validates. Rounds 5 and 6 used agents that
  read files.
- Every draft of every run is judged. Try 1 has one packet per model and run, with R, F and FV side by side. Tries
  2 and 3 have one packet per model and pair of runs, with F and FV. Each packet also holds round 5's two anchors,
  the Fable A0 and A5 run-1 drafts, so a task has 5 or 6 candidates. The order is shuffled per task and the key
  stays in `round-7/keys/`.
- Class 1 is `check.py`'s hits. Class 2 is bold-led list items of any length plus scaffolding lead-ins
  (`leadins.py`, round 6's copy).
- For claim 1's third test, one clean Fable call grouped the 28 fail reasons of R and F by the statement each
  objects to. It saw an id, the task and the judge's reason, with no arm name
  (`round-7/runs/label/fail-reasons.json`). I read the groups against the reasons and changed none.
- The first unit was done by hand: the Fable F run 1 call from the shell, then `check.py`, `leadins.py` and `grep`
  on its draft. The script's counters gave the same numbers (10 class-1 hits, 0 bold-led items, 1 lead-in, 4,073
  tokens per document), and its run on that unit skipped the saved call.
- Tries 1 to 3 took 74 calls with no retry: 1 test question, 16 drafts, 24 reviews, 32 judge calls and 1 grouping
  call. They cost $31.81: drafts $4.41, reviews $7.74, judges $19.47, grouping $0.11 and the test question $0.08.
  Try 4 took 41 more calls and $11.12: 8 drafts $1.36, 8 reviews $1.74, 8 rubric judge calls and 1 retry $3.99, 4
  paired judge calls $1.62, and 12 calls with a wrong prompt $2.41. The round's total is 115 calls and $42.93.

**Claim 1: the flat line costs no accuracy. It holds.** Sums over 16 drafts, with the four runs in brackets. Gate
fails are of 32 judgments.

| model | arm | gate fails | mean of D3 and D7 | D3 | D7 | bold-led items | class-1 hits | lead-ins |
|---|---|---|---|---|---|---|---|---|
| Fable | R | 10 (3+0+5+2) | 4.188 (4.06, 4.38, 4.06, 4.25) | 4.12 | 4.25 | 12 (4+0+4+4) | 16 (6+2+6+2) | 3 (1+1+1+0) |
| Fable | F | 4 (1+1+0+2) | 4.531 (4.62, 4.50, 4.62, 4.38) | 4.25 | 4.81 | 2 (0+2+0+0) | 24 (10+2+6+6) | 4 (1+1+1+1) |
| Opus | R | 5 (2+0+2+1) | 4.016 (4.19, 4.12, 3.88, 3.88) | 3.97 | 4.06 | 19 (8+3+4+4) | 31 (7+6+7+11) | 9 (5+4+0+0) |
| Opus | F | 9 (3+2+1+3) | 4.422 (4.44, 4.38, 4.44, 4.44) | 4.09 | 4.75 | 0 (0+0+0+0) | 23 (5+5+6+7) | 3 (0+1+1+1) |

- Pooled, F failed the gate 13 times of 64 and R 15 times, against a limit of 21.
- On Fable F failed 4 of 32 against R's 10 (limit 14). On Opus F failed 9 of 32 against R's 5, which meets the
  limit of 9 exactly.
- Five fail reasons appear only under F, each in one F draft: the PR body places the cropped-thumb tests in
  `test_range_click.py` (Opus run 1), the reply sends the browser proof to all five follow-up issues (Opus run 4),
  the issue body makes the code review the actor that deferred the finding (Fable run 4), the proof section writes
  "port setup error" for the grepped string `SETUP ERROR` (Fable run 2), and the proof section calls 9335 a CDP port
  (Opus run 2). None reaches 2 drafts.
- Bold-led items fell from 12 to 2 on Fable and from 19 to 0 on Opus. Class-1 hits rose from 16 to 24 on Fable and
  fell from 31 to 23 on Opus. Round 6's safety line for class 1 was R's + 2, and the Fable result here is 8 over R.
  One Fable F run holds 10 of the 24.
- The most common fail reason is shared by both arms: the proof section states "no port clash" as fact (8
  judgments, 6 on R drafts and 2 on F drafts).

**Claim 2: the review pass gives uplift. Not proven.** All three tries share the same 16 F drafts per model and the
same four tasks, so they are three readings of one sample. Gate fails are of 32 judgments. Per-run values are in
`round-7/results/tables.md`.

| try | what changed | model | (a) mean of D3 and D7: F, FV, gap | (b) class 1 + 2: F, FV | (c) gate fails: F, FV | (d) tokens per document: F, FV, ratio | result |
|---|---|---|---|---|---|---|---|
| 1 | round 6's instruction with the six lines, unchanged | Fable | 4.531, 4.609, +0.078 | 30, 7 | 4, 1 | 4,155, 9,131, 2.20 | fails (a) |
| 1 | | Opus | 4.422, 4.531, +0.109 | 26, 14 | 9, 0 | 3,545, 7,444, 2.10 | fails (a) |
| 2 | the whole flat-line rules file in place of the six lines, five lines aimed at D3 (a 30-word limit, one idea per sentence, a description before each ID, plain rewording, leave clear sentences), and `check.py`'s hit list | Fable | 4.219, 4.281, +0.062 | 30, 10 | 6, 0 | 4,155, 9,662, 2.33 | fails (a) |
| 2 | | Opus | 4.266, 4.406, +0.140 | 26, 5 | 5, 2 | 3,545, 7,992, 2.25 | fails (a) |
| 3 | the six lines again, an instruction to change as little as the fixes need, four narrow lines (split only sentences over 30 words and add no nested list, a description before each ID, say each point once, no mention of the writing task), and the hit list | Fable | 4.406, 4.547, +0.141 | 30, 8 | 7, 3 | 4,155, 9,382, 2.26 | fails (a) |
| 3 | | Opus | 4.391, 4.484, +0.093 | 26, 6 | 4, 2 | 3,545, 7,603, 2.14 | fails (a) |

- Rules (b), (c) and (d) passed in every try on both models. The review cut the class-1 plus class-2 count by 46%
  to 81% and lowered the gate fails in all six cells (35 fails of 192 judgments before review, and 8 of 192 after).
- Rule (a) failed in every try. The six gaps run from +0.062 to +0.141. All six are positive and none reaches half
  of 0.25.
- The F drafts leave little room. Their D7 was 4.81 and 4.75 in try 1, and a reviewed draft reached 4.97 and 4.81.
  D3 moved from 4.25 to 4.25 on Fable and from 4.09 to 4.25 on Opus.
- Try 2 raised D3 on Opus (4.03 to 4.38) and gained nothing on D7. The judges' notes on its drafts name runs of
  short sentences (12 notes of 64), nested lists (8) and a point said twice (6). `round-7/tries.md` logs each
  change and its reason.
- The same F drafts scored 4.531, 4.219 and 4.406 on Fable across the three tries' packets, and 4.422, 4.266 and
  4.391 on Opus. That spread of 0.31 and 0.16 between judge calls is larger than any gap the review produced.
- The best instruction by the smallest gap of the two models is try 1's (+0.078 and +0.109), followed by try 3's
  (+0.141 and +0.093). `round-7/arm-text/review-v1.txt` and `review-v3.txt` hold them.

**Confirmation of tries 1 to 3.** None ran, because no try passed. The two held-out tasks in
`round-7/tasks-heldout.md` (the body of the merged pull request that checks a ref again after the pacing wait, and
a reply to the owner about the night's merges) were written before try 1 and first used in try 4.

**Try 4: the review pass on fresh drafts, under a revised rule. Not proven.** After try 3 the coordinator judged
rule (a) badly posed, for the two reasons above: F's D7 sat near the top of the scale, and one unchanged text moved
by 0.4 between packets. Rule (a) stays in the table above as a failed rule for tries 1 to 3. Try 4 is a separate
test under a revised rule, fixed in the coordinator's message before any of its calls ran. It is the only test of
that rule.

- The review version is `review-v1.txt`, unchanged, chosen before the fresh data because it is the simplest and had
  the fewest gate fails.
- The drafts are fresh: 2 new F runs per model on the four tasks (r5, r6) and 2 F runs per model on the two
  held-out tasks (h1, h2), so 12 documents per model. One review call follows each F call.
- The rubric judges ran as before. The two held-out packets per model hold no anchors, because round 5's anchor
  drafts exist for the four tasks only.
- A paired judge is new. For each document an Opus call and a Fable call see the task and the two versions, F and
  FV, labelled 1 and 2 with no arm names. They answer which one serves the stated reader better (clearer on the
  first read, free of AI-writing habits, faithful to the material), or "tie", and name any fact problem in each
  version. One call per judge model and writer model holds all 12 pairs. A seeded shuffle sets the pair order and
  which version is 1, and `round-7/keys/pair-v1-*.json` holds the result. FV was version 1 in 24 of the 48
  judgments.
- The revised rule, on each model alone: (p) FV wins minus F wins is at least 6 of the 24 paired judgments, (c2)
  FV's rubric gate fails are at most F's, (b) FV's class-1 plus class-2 count is lower, and (d) FV's tokens per
  finished document are at most 2.5 times F's.

Sums and means over 12 documents per model, with runs r5, r6, h1 and h2 in brackets. Gate fails are of 24 rubric
judgments.

| model | arm | gate fails | mean of D3 and D7 | D3 | D7 | class 1 + class 2 | tokens per document |
|---|---|---|---|---|---|---|---|
| Fable | F | 5 (2+1+0+2) | 4.375 (4.69, 4.62, 4.00, 3.62) | 4.08 | 4.67 | 16 (1+2+5+8) | 4,721 (4,295, 3,987, 6,009, 5,756) |
| Fable | FV | 1 (1+0+0+0) | 4.521 (4.50, 4.69, 4.50, 4.25) | 4.38 | 4.67 | 6 (2+3+1+0) | 9,876 (9,090, 8,865, 11,954, 11,390) |
| Opus | F | 4 (1+2+0+1) | 4.125 (4.31, 4.06, 4.00, 4.00) | 3.83 | 4.42 | 25 (2+13+7+3) | 3,831 (3,450, 3,611, 4,509, 4,354) |
| Opus | FV | 1 (0+0+0+1) | 4.354 (4.31, 4.69, 4.00, 4.12) | 4.12 | 4.58 | 10 (2+2+6+0) | 8,026 (7,383, 7,547, 9,333, 8,962) |

| model | (p) FV wins, F wins, ties: margin | (c2) gate fails: F, FV | (b) class 1 + 2: F, FV | (d) ratio | revised rule | rule (a), for reference |
|---|---|---|---|---|---|---|
| Fable | 13, 7, 4: +6, needs +6 | 5, 1 | 16, 6 | 2.09 | passes | +0.146 |
| Opus | 9, 6, 9: +3, needs +6 | 4, 1 | 25, 10 | 2.10 | fails (p) | +0.229 |

Paired judgments, as FV wins, F wins and ties:

| model | four existing tasks (16) | two held-out tasks (8) | Opus judge (12) | Fable judge (12) |
|---|---|---|---|---|
| Fable | 9, 3, 4 | 4, 4, 0 | 6, 4, 2 | 7, 3, 2 |
| Opus | 7, 5, 4 | 2, 1, 5 | 4, 2, 6 | 5, 4, 3 |

- The claim is not proven under the revised rule. Fable passes all four tests, with (p) exactly on its line. Opus
  passes (c2), (b) and (d) and fails (p) by 3.
- On the held-out tasks alone the margin is 0 on Fable and +1 on Opus. On Fable the reviewed pull-request body won
  all 4 judgments and the reviewed reply to the owner lost all 4. Both judges gave one reason for the reply: the F
  draft told the reader up front that two open items follow and labelled them, and the review removed that
  sentence and the label and wrote "issue" before every number. The review's own rules ask for those edits (no
  lead-in that announces what follows, no bold labels, no bare IDs).
- On Opus 9 of the 24 judgments are ties, 5 of them on the 8 held-out judgments.
- The paired judges named 2 fact problems in reviewed drafts, both for one Fable document (the reply in run r6):
  it calls #340 a "thread", and the notes say only "flake comments on #340". They named none in the Opus reviewed
  drafts. They named 13 in F drafts (7 on Fable, 6 on Opus), listed in `round-7/results/tables.md`.
- Rule (a) would have failed again: +0.146 and +0.229.
- The two anchor packets of this try scored A0 at 3.562 and 3.375 and A5 at 4.188 and 4.375, inside the earlier
  range.

**Anchors.** Each cell gives gate fails of 8 judgments, then the mean of D3 and D7, for the same text.

| packets | A0, brief only (round 5, Fable, run 1) | A5, `SKILL.md` (round 5, Fable, run 1) |
|---|---|---|
| try 1, Fable runs 1 to 4 | 3; 3.438 · 2; 3.375 · 3; 3.312 · 3; 3.375 | 1; 4.188 · 0; 4.188 · 1; 4.125 · 1; 4.188 |
| try 1, Opus runs 1 to 4 | 3; 3.625 · 1; 3.312 · 2; 3.312 · 0; 3.375 | 1; 4.375 · 0; 4.250 · 1; 4.375 · 0; 4.188 |
| try 2, Fable runs 1 and 2, 3 and 4 | 3; 3.312 · 3; 3.312 | 0; 4.125 · 1; 3.938 |
| try 2, Opus runs 1 and 2, 3 and 4 | 2; 3.500 · 1; 3.375 | 2; 4.125 · 0; 4.000 |
| try 3, Fable runs 1 and 2, 3 and 4 | 2; 3.312 · 3; 3.562 | 0; 4.062 · 1; 4.312 |
| try 3, Opus runs 1 and 2, 3 and 4 | 4; 3.250 · 2; 3.562 | 2; 4.125 · 1; 4.375 |

Both anchors moved by more than 0.25 between packets: A0 by 0.375 (3.250 to 3.625) and A5 by 0.437 (3.938 to
4.375). Rule (a)'s margin of 0.25 is therefore smaller than the packet-to-packet movement of one unchanged text.
Within a packet F and FV meet the same two judge calls, and every claim-2 gap is computed inside packets.

**Recommendations** (this round edited no rules file).

1. Make the flat-line edit in `RULES.md`. Claim 1 holds on all three tests. The Opus gate count sits exactly on its
   limit (9 against 5 + 4).
2. Do not adopt the review pass on this evidence. It failed the original rule in three tries and the revised rule
   on Opus. In all four tries it lowered the mechanical counts and the gate fails, at 2.1 to 2.3 times the tokens
   per document. Paired judges preferred the reviewed draft by +6 of 24 on Fable and +3 of 24 on Opus.
3. Before another try, look at the lead-in rule. On the held-out reply the paired judges preferred the draft that
   kept its announcing sentence and labels, 4 judgments to 0 on Fable.

**What went wrong, and deviations from the brief.**

- **Four tries ran of the ten allowed.** A try cost about $8. After try 3 the total was $31.81, so a fourth try
  under the original rule could not have been confirmed under $45. Try 4 took the rest of the budget: the round
  cost $42.93.
- **A bug in `prove.py` wasted 12 calls and $2.41 in try 4.** The script built the held-out drafting prompt from
  the four existing tasks and then rejected each reply for having four sections, three times per call. The fix is
  one pattern in `tset()`. The 12 replies are kept as `runs/*/F-h*.wrongprompt*.json` with their prompt, and they
  count toward the cost. No judgment used them.
- **One judge reply in try 4 was invalid JSON** and was retried once ($0.46).
- **Try 4's paired judging is batched.** One call holds the 12 pairs of a writer model, where the coordinator's
  design allowed one call per document. The prompt tells the judge to treat each pair on its own.
- **Try 4's calls ran 3 at a time** so the budget guard's allowance for calls in flight left room to finish.
- **Rule (a) is hard to pass from F's level.** F's D7 was within 0.25 of the top score in try 1 on both models, so
  the whole gain had to come from D3. The rule was applied as written.
- **"Mean of D3 and D7" is read as the mean of both scores over all of an arm's judgments.** The brief did not
  spell it out.
- **The grouping of fail reasons is a model call.** The brief asked for reasons that appear only under F and gave
  no method. A hand file, `round-7/results/fail-reason-overrides.json`, can correct a label, and none was needed.
  A reason that objects to two statements sits in two groups.
- **Try 1's packets differ in shape from the later ones.** They hold 5 candidates per task (R, F, FV and the two
  anchors), and tries 2 and 3 hold 6 (two runs of F and FV).
- **The F drafts were judged three times and the R drafts once.** Claim 1 uses try 1's judgments only.
- **The held-out packets would have had no anchors.** Round 5's anchor drafts exist for the four tasks only.
- **The judge prompt changed in two places.** It points at the rubric and packet inline, where round 6's named two
  files, and it asks for the JSON as the reply. `prove.py` holds the text.
- **The budget guard counts $0.75 for each call in flight.** A running call has no saved cost yet.
- **The hand-run first unit covers one draft call and its counts.** The review and judge calls of that unit ran
  through the script, and I read all 40 judgments of that packet against the key afterwards.
- **Fable's class-1 count rose under F** (24 against 16). Claim 1's rule does not test it. Round 6's rule would
  have called it unsafe.
- **Tries 2 and 3 were written after reading the judges' notes on the same drafts.** A pass in either would have
  needed the confirmation run for that reason.

Tables, every fail reason by group and per-run values: `round-7/results/tables.md` and `verdict.json`.



```sh
B=<folder with passages.md, rubric.md, arms/>; K=<separate folder for the key>
python3 scripts/blind.py $B $K        # writes $B/judge/packet.md and $K/key.json
python3 scripts/score.py $B $K judge-a.json judge-b.json
python3 scripts/tells.py passages.md arms/*.md
python3 round-2/scripts/voice.py $B               # edit depth and voicing, per arm
python3 round-3/scripts/check.py passages.md arms/*.md   # clefts, "not X" forms, bare IDs
```
