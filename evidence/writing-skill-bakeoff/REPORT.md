# Writing-skill bake-off (round 1 2026-12-17, round 2 2026-12-18)

Stage: tooling selection · Verdict: **crisp-writing**, installed at `dev-skills/crisp-writing/`. Round 1 picked
humanizer (blader/humanizer v5.0.0). Round 2 merged humanizer, both pstack skills and the Flutter style skill into
crisp-writing, added a sentence-voicing pass, and beat humanizer in a second blind test. Round 3 added the owner's
house rules (clefts, "not X but Y" forms, false choices, plain description first, IDs kept secondary) and tested them
on three held-out passages as well. Rounds 2 and 3 are at the end.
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

## Rerun

```sh
B=<folder with passages.md, rubric.md, arms/>; K=<separate folder for the key>
python3 scripts/blind.py $B $K        # writes $B/judge/packet.md and $K/key.json
python3 scripts/score.py $B $K judge-a.json judge-b.json
python3 scripts/tells.py passages.md arms/*.md
python3 round-2/scripts/voice.py $B               # edit depth and voicing, per arm
python3 round-3/scripts/check.py passages.md arms/*.md   # clefts, "not X" forms, bare IDs
```
