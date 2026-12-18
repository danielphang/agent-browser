# Writing-skill bake-off (2026-12-17)

Stage: tooling selection · Verdict: **humanizer** (blader/humanizer v5.0.0) chosen, installed at `dev-skills/humanizer/`.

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
  installed copy carries that as a local rule (`dev-skills/humanizer/SKILL.md`).

## Rerun

```sh
B=<folder with passages.md, rubric.md, arms/>; K=<separate folder for the key>
python3 scripts/blind.py $B $K        # writes $B/judge/packet.md and $K/key.json
python3 scripts/score.py $B $K judge-a.json judge-b.json
python3 scripts/tells.py passages.md arms/*.md
```
