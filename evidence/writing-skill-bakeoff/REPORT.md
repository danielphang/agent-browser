# Writing-skill bake-off (round 1 2026-12-17, rounds 2 to 4 2026-12-18)

Stage: tooling selection · Verdict: **crisp-writing**, installed at `dev-skills/crisp-writing/`. Round 1 picked
humanizer (blader/humanizer v5.0.0). Round 2 merged humanizer, both pstack skills and the Flutter style skill into
crisp-writing, added a sentence-voicing pass, and beat humanizer in a second blind test. Round 3 added the owner's
house rules (clefts, "not X but Y" forms, false choices, plain description first, IDs kept secondary) and tested them
on three held-out passages as well. Round 4 tested a 455-word rules file, `RULES.md`, as the text every session
loads, and tested drafting from scratch for the first time. Rounds 2 to 4 are at the end.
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



```sh
B=<folder with passages.md, rubric.md, arms/>; K=<separate folder for the key>
python3 scripts/blind.py $B $K        # writes $B/judge/packet.md and $K/key.json
python3 scripts/score.py $B $K judge-a.json judge-b.json
python3 scripts/tells.py passages.md arms/*.md
python3 round-2/scripts/voice.py $B               # edit depth and voicing, per arm
python3 round-3/scripts/check.py passages.md arms/*.md   # clefts, "not X" forms, bare IDs
```
