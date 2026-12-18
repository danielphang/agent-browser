# Source

`crisp-writing` merges four skills from three authors into one and adds a voicing pass. Written 2026-12-18 for agent-browser.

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
