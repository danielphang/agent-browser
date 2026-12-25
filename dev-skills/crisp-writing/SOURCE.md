# Source

`crisp-writing` merges four skills from three authors into one and adds a voicing pass. Written 2026-12-18 for agent-browser. [`eval/README.md`](eval/README.md) tells how it was chosen, built and tested.

| Source | Version | License | What it contributed |
|---|---|---|---|
| [blader/humanizer](https://github.com/blader/humanizer) `skills/humanizer/SKILL.md` | v5.0.0, commit 8ae163ec (2026-12-13) | MIT | The protect rules, most of the slop catalog (staging, rhythm, inflation, formatting, chat residue), the final compare step, the "what to return" table |
| pstack `unslop` (Lauren Tan) | plugin 0.15.51 | MIT | Rules not in humanizer: abstract metaphor nouns, personified code, "say what it does", one name per thing, plain words, filler list |
| pstack `technical-writing` (Lauren Tan) | plugin 0.15.51 | MIT | Diátaxis mode choice, STE sentence-length limits, Global English pointer rules, PR-body guidance |
| [flutter/website](https://github.com/flutter/website/tree/main/.agents/skills/site-skills-write-technical-docs) `site-skills-write-technical-docs/SKILL.md` | commit c4b2b80a (2026-12-04) | CC BY 3.0 (adapts the Google developer documentation style guide, CC BY 4.0) | Second person, present tense, conditions before instructions, no anthropomorphism, the mechanics list. Its `references/` folder (about 15,000 words) was not copied. |

## Changes from the sources

- Merged duplicate rules: the AI word list, dashes, bold labels, active voice, filler, sentence case, and chatbot residue each appear once.
- **Added section 2, "Voice".** Humanizer tells the writer to leave working text alone. In the first bake-off it kept 65% of sentences verbatim. Section 2 makes the writer test every sentence and rebuild the ones that fail: actor first, verbs instead of nominalizations, fewer hidden-action copulas, the point first.
- **Added the actor rule.** In the first bake-off, unslop's "active voice, name the actor" led it to write "abx hands the remaining risk to a human". The source named no actor, and both judges failed the rewrite on fidelity. Section 2 rule 3 allows only actors the source names.
- **Removed humanizer's permission** to add "a fact you know to be true". Here every claim must trace to a source.
- Relaxed unslop's bans on colons and parentheses: the rubric's sources (Wikipedia's "Signs of AI writing") flag forced dash suppression as its own tell.
- Dropped humanizer's guidance for personal and informal writing (samples, essays, rants), and Flutter's Dart- and Flutter-specific rules.
- Wrote new examples. None comes from the bake-off passages.
- **After the second bake-off (not re-tested):** both judges marked the merged skill down for counting and framing lead-ins ("The first proposal needs six changes:", "for three reasons") and for labels flattened to one word. The Google rule "introduce a list with a complete sentence" pushed the writer to invent those sentences. Section 4 now allows only a lead-in the source supports, and section 3 says to keep a label's meaning. `evidence/writing-skill-bakeoff/round-2/crisp-writing.tested.md` is the exact text the judges scored.

## Round 3 (2026-12-18): the owner's house rules

The owner found Claude habits that no tested skill fixed, and asked for five rules. Each is now in `SKILL.md`:

- **Clefts** such as "is the part that" and "the one that" (section 3).
- **"Not X but Y" in all its forms**, including "X, not Y", "X rather than Y" and "X instead of Y" (section 3).
- **False choices**: two things presented as alternatives when both apply (section 3).
- **A plain description first**, before names, codes and detail (section 2, rule 11).
- **IDs kept secondary**: no bare issue number, hash or finding code as the subject or object of a sentence (section 2, rule 12).

`check.py` counts candidates for the first two patterns and for bare IDs.

A third blind test covered the six passages from rounds 1 and 2 plus three held-out passages from agent merge reports. Two judges scored seven versions. The new rules scored 96.2 and 94.3 over two runs, against 93.3 for the round-2 skill and 92.0 for humanizer. On the checker, the flagged patterns fell from 21 in the source (1 cleft, 7 "not X" forms, 13 bare IDs) to 1 or 2 per run.

**Lines added after the test (not re-tested):**
- "Copy each ID exactly; don't infer what it means." One run expanded "r2" to "round 2" and added an expectation the source only implied. One judge failed it on the first scoring.
- The verdict-stacking example in the cleft item.
- The pointer to `check.py`.

A patch that allowed "X rather than Y" for two real options was tested and dropped: it brought back bare IDs and "instead of".

Until round 3, the mode list's example "Keep the inner shape." came from a test passage. It now reads "Keep the retry queue." Runs with and without that example scored the same on that passage.

## Round 4 (2026-12-18): an always-on rules file

`RULES.md` is a 455-word version of `SKILL.md` for the repo's `CLAUDE.md` to import into every context. It keeps the
protect rules, the five house rules, the core voice rules (actor first, verbs in place of nouns, point first) and a
short list of tells to cut. Its examples are new, and none comes from a bake-off passage. It sends long documents and
rewrites to `SKILL.md`.

A fourth blind test compared it with the full skill on twelve rewrite passages and four drafting tasks. `RULES.md`
had fewer fact-gate fails (2 against 5) and fewer checker hits (2 against 10) on rewrites, at about 1,000 tokens against
5,200. The full skill scored higher on text that passed the gate. `eval/README.md` and
`evidence/writing-skill-bakeoff/REPORT.md` give the numbers.

The skill's description now reads "Use when writing or editing prose here", in the third person.

**After round 4 (untested).** Removed the stacked-verdict example from the cleft rule. It rewrote "It is right, and it
handled every request" as "It handled every request, so keep it.", which drops the verdict; a full-skill run made the
same cut on the owner's P4 sentence and failed the fact check.

## Round 8 (2026-12-24): four lines from the owner's "Plain, concrete writing" rules

The owner supplied a 275-word rule set and asked what it would add. Eight of its lines that `RULES.md` lacked were
tested as a block on six tasks (three writers per rule set, two blind checkers). Four went into `RULES.md`; three remain (see the end of this section):

- Concrete terms: explained labels left without their meaning fell from 3.5, 3.5 and 4.0 of 12 to 2.0, 1.0 and 0.5.
  The line alone helped on Fable and did nothing in the one Opus run.
- Warnings first: the prerequisite and the warning came before their step in 2 of 2 cases in every run, against 1, 1
  and 0.
- No search accounts or identifier lists: a status reply fell from 422 words to 349.
- A list for sentence-length table cells: 0 cells over 15 words, against 6.

Left out: "say each fact once" (inside the run-to-run spread), "say what is unverified" and "leave clear prose alone"
(no effect), and "one name per thing" (not measured). The owner's rules alone wrote 68 bold-label list items against 3
and 15.5 unsupported claims against 9.0, so they do not replace `RULES.md`.

**Dropped the same day: the "Concrete terms" line.** Alone it replaced 3 of 6 explained labels in both Fable runs and
none in the one Opus run, made Fable's text 6.5% longer, and moved neither the reader test nor the blind picks. It acts
only on labels the passage already explains. A second test on 19 unexplained labels showed the owner's unguarded
wording adds meanings the source never states (1 to 20 of 57 on Fable and 10 to 19 on Opus under an "add nothing"
brief); inside `RULES.md` every wording added 0 to 2. The owner's bar was to drop it if its value was in question.
Data: `~/.claude/projects/-Users-dphang-dev-agent-browser/handoff-2026-12-22/invent-eval-2026-12-24/` (outside the repo).

The remaining three lines sit under "Order and layout"; that heading is untested. Results,
protocol, tasks and all 90 outputs: `evidence/writing-skill-bakeoff/round-8/` (`results.md` first).
