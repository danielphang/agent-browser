# Rubric: modern technical documentation (passage rewrites)

Round 5 change (2026-12-19): the judges score three things only: Gate G, D3 and D7. The packet shows each task exactly as the writers got it: the Context line, the Source line and the material. All three are provided facts, so a draft may use a path or name from the Source line. Read Gate G as "adds nothing beyond the provided facts", as in round 4. No other text in this rubric changed.

Round 4 drafting change (2026-12-18): the candidates are drafts written from scratch from the material shown as SOURCE, so read Gate G as "adds nothing beyond the provided facts". A draft fails the gate if it adds a fact, cause, actor, number, example, promise or claim the material lacks, or changes a fact, number, name, identifier, condition, negation or level of certainty. Leaving out material the stated reader does not need is a D1 or D4 question, not a gate fail. "Compare against the source" below means: compare against the material. Weights are unchanged.

Round 3 change (2026-12-18): the owner added house rules, folded into D2 (plain description first), D3 (no bare IDs as subject or object) and D7 (clefts, "X, not Y" forms, false choices). Weights are unchanged.

Use this rubric to score a rewrite of a 100 to 300 word passage of product or engineering documentation. The judge sees the **source passage** and the **rewrite**. Scoring has two stages:

1. **Gate G (fidelity), pass or fail.** A rewrite that fails the gate scores 0 overall, whatever its style.
2. **Seven dimensions, D1 to D7, each scored 1 to 5.** Anchors are given at 1, 3 and 5. Use 2 and 4 for in-between cases. Suggested weights are in brackets. The weights sum to 100. Weighted total = Σ(score × weight) / 5.

Score each dimension on its own. A rewrite can be plain but sloppy, or slop-free but hard to act on. Compare against the source: if the source already did something well and the rewrite kept it, that earns full credit. "Leave it alone" is a valid edit.

---

## Gate G: Factual fidelity (hard gate)

**What it measures.** Whether the rewrite says exactly what the source says. The rewrite must not add, drop or change any fact, number, unit, name, version, command, flag, file path, identifier, error text, link target, condition, negation, causal claim, requirement level (must, should, may) or degree of certainty.

**Fail** if any of these occurs:
- It adds a fact, cause, actor, example value, default, limit or promise that the source lacks. A plausible addition still fails.
- It drops a fact, step, warning, condition, exception or prerequisite.
- It changes a number, unit, name, command, path, flag, identifier, quoted string or link target, even in casing or punctuation inside code.
- It changes the strength of a claim: "may" becomes "will", "usually" is dropped, "must" becomes "should", or a hedge that carried real uncertainty is deleted.
- It reverses or blurs a condition or negation ("unless" becomes "if", "only if" becomes "if").

**Pass** if every source fact maps to the rewrite unchanged in meaning. Reordering, merging, splitting and rewording are fine. So is turning prose into steps, as long as no step is invented.

**Judge procedure.** List each atomic fact in the source, including literals in code font. Tick each one in the rewrite. Then scan the rewrite for sentences that point to no source statement.

Sources: Write the Docs, "Current: consider incorrect documentation to be worse than missing documentation" (https://www.writethedocs.org/guide/writing/docs-principles/). The fact-preservation clauses in the finalist skills set the standard to beat. This gate is a bake-off requirement, not a style-guide rule.

---

## D1. Reader, purpose and mode fit [15]

**What it measures.** Whether the passage serves one reader doing one job, in one Diátaxis mode: tutorial (learning), how-to (task), reference (lookup) or explanation (understanding). It also checks that the register fits that mode: conversational but not frivolous, dry in reference, opinion only in explanation.

- **5:** The mode is clear and consistent. A how-to holds actions, a reference holds facts, an explanation holds reasons. The register suits a developer audience: second person, present tense, no hype, no jokes that don't translate. Nothing is pitched at the wrong reader.
- **3:** It mostly holds one mode, but drifts. Examples: a reference paragraph that editorializes, or a how-to that detours into background. Tone is professional but uneven, for example a stray "please" or "simply", or one marketing adjective.
- **1:** Modes are mixed so the reader can't tell whether to act or learn. The tone is promotional, chatty or condescending ("easily", "just", exclamation marks, "we" meaning "you"). Or it changes the audience the source addressed.

Sources: Diátaxis (https://diataxis.fr/, https://diataxis.fr/quality/). Google style highlights: "Be conversational and friendly without being frivolous", "Use second person" (https://developers.google.com/style/highlights). Microsoft "Write like you speak", "Project friendliness" (https://learn.microsoft.com/en-us/style-guide/top-10-tips-style-voice).

## D2. Front-loading and scannability [15]

**What it measures.** Whether the most important information comes first, and whether a skimming reader can find what they need.

- **5:** The first sentence states the answer, outcome or purpose. Paragraphs and list items open with their key concept, described in plain words before any name, code or ID. Headings, if any, are descriptive and in sentence case. Lists are used where content has list shape (steps, three or more parallel items) and not elsewhere. Link text names its target.
- **3:** The point arrives in sentence two or three, after context. Structure is acceptable but generic: label headings ("Overview"), or bullets where two sentences would do.
- **1:** The key fact is buried mid-paragraph or at the end. The text has wall-of-text prose for steps, or a list for every sentence. Headings are decorative or in Title Case. "Click here" or "this page" links.

Sources: Microsoft "Get to the point fast… Front-load keywords for scanning" and "When in doubt, don't capitalize" (top-10 tips URL above). Write the Docs "Skimmable": headings descriptive and concise, hyperlinks surround words that describe the link, paragraphs and list items begin with identifiable concepts. Google highlights: sentence case, numbered lists for sequences, descriptive link text. digital.gov plain language "Short sections" (https://digital.gov/guides/plain-language/writing).

## D3. Plain-language clarity [15]

**What it measures.** Whether each sentence is understood on the first read.

- **5:** Mostly one idea per sentence. Sentences average about 15 to 20 words, none over about 30, and lengths vary naturally. The text uses active voice with a named actor, and passive only when the actor is unknown or irrelevant. It uses present tense and everyday words ("use", not "utilize" or "leverage"). Every pronoun has an obvious antecedent. Terms are defined or linked at first use if the reader may not know them. No noun stacks of 4 or more words. No bare ID (issue or PR number, commit hash, finding code such as "R1-N2", round label such as "r2") is the subject or object of a sentence: the sentence says what the thing is, and the ID is secondary, so deleting it leaves the sentence understandable. Count each bare ID as a clarity lapse.
- **3:** Generally clear, with one or two sentences that need rereading. Examples: a long sentence carrying two ideas, an unnecessary passive, a vague "this", one formal word.
- **1:** Frequent rereading is needed. The text has long, nested sentences, pervasive passives, future or conditional tense where present works, and jargon or acronyms left undefined. Or it overcorrects into telegraph style with dropped articles and verbs.

Sources: digital.gov plain language guide (formerly plainlanguage.gov, Federal Plain Language Guidelines): shorter words, short sections, active voice, present tense (https://digital.gov/guides/plain-language/writing). Google highlights: active voice, global audience. ASD-STE100 Simplified Technical English (sentence-length limits). The limits come via the simple-english and pstack technical-writing skills. I did not read the standard itself.

## D4. Concision and specificity [15]

**What it measures.** Whether every sentence carries information, and whether claims are concrete.

- **5:** No filler ("in order to", "it is important to note", "basically"). No restated points. No generic sentence that could appear unchanged in another product's docs. Claims are concrete, naming the mechanism, number, component or condition the source gives. The text is shorter than the source or the same length, unless the source was cryptic.
- **3:** Some throat-clearing or one redundant sentence. A vague claim survives where the source offered a specific one, such as "improves performance" when the source gave "cuts p99 latency by 40 ms".
- **1:** Padded with preambles, recaps, generic benefits ("streamlines your workflow") or vague declaratives ("the implications are significant"). It is longer than the source with no added clarity.

Sources: Microsoft "Use bigger ideas, fewer words", "Be brief… Prune every excess word". Google word list and highlights. Wikipedia "Signs of AI writing" sections "Superficial analyses" and "Undue emphasis on significance" (https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing).

## D5. Actionability of instructions [10]

**What it measures.** Whether a reader can act on the passage without guessing. If the passage has no procedure, score whether the reader can tell what to do with the information: the next step, the condition that applies. Score 5 if nothing is actionable and nothing is lost.

- **5:** The text uses imperative verbs, one action per step, and numbered steps for sequences. The condition or purpose comes before the instruction ("To deploy, run…", "If the build fails, …"). Warnings come before the step they guard. The expected result is stated where the source gives it. Commands and UI elements are formatted distinctly.
- **3:** The steps are followable, but some instructions are narrated ("You will then want to…"), several actions share one step, or a condition trails its instruction.
- **1:** Instructions are hidden in descriptive prose or in the passive ("The file should be edited"). Order is ambiguous. A warning comes after the destructive step.

Sources: Google highlights "Put conditions before instructions, not after", "Use numbered lists for sequences". Microsoft Writing Style Guide "Procedures and instructions" (section index on the top-10 page). digital.gov "Active voice makes it clear who should do what".

## D6. Consistency and mechanics [10]

**What it measures.** Terminology discipline and doc conventions.

- **5:** One name per concept throughout, with no elegant variation. Code, commands, paths and flags are in code font. UI labels are bold. Serial comma. Unambiguous dates. No Latin abbreviations (e.g., i.e., etc.). Formatting matches the source's conventions, such as Markdown flavor and heading levels.
- **3:** One or two lapses. Examples: a synonym swap ("config", then "settings file"), one identifier not in code font, Title Case once.
- **1:** Several names for the same thing, mixed formatting conventions, and code identifiers rendered as prose or vice versa.

Sources: Google highlights (code font, UI in bold, serial commas, unambiguous dates, sentence case). Write the Docs "Consistent: use consistent language and formatting". Microsoft "Remember the last comma".

## D7. AI-slop tells [20]

**What it measures.** The density of recognizable LLM writing patterns, and whether the rewrite avoided them without overcorrecting. Count tells using the list below. Normalize per 100 words. Then adjust for severity: structural tells such as negative parallelism and chatbot residue weigh more than a single vocabulary word. As Wikipedia warns, one AI word alone proves nothing, but clusters do.

- **5:** No tells, or at most one weak tell, per 100 words. Punctuation is varied and natural: commas, colons, parentheses and periods each where they fit, with no tic. No overcorrection signs, such as uniformly short 8 to 15 word sentences, all hedges stripped, or parentheticals banned into awkward splits.
- **3:** About 1 to 2 tells per 100 words, or one structural tell. Examples: a "not just X but Y" (including "X, not Y", "X rather than Y" and "X instead of Y" where nobody proposed Y), a false choice (two things presented as alternatives when both apply or they work at different times), a cleft such as "is the part that" or "the one that", a trailing "-ing" significance clause, a bold-label bullet list, a closing summary sentence. Or noticeable overcorrection, such as a staccato rhythm or every sentence the same length.
- **1:** 3 or more tells per 100 words, or several structural tells. Examples: em-dash chains, rule-of-three padding, "serves as" or "boasts", chatbot openers or closers, emoji headings, vague "experts say".

Sources: Wikipedia, "Signs of AI writing" (last edited 17 December 2026): AI vocabulary by era, copula avoidance, negative parallelisms, rule of three, superficial "-ing" analyses, vague attributions, collaborative-communication residue. The Style subsection covers Title Case headings, boldface overuse, inline-header vertical lists, emoji in headings and lists, and curly quotes. The em-dash entry is now listed as historical (2022 to September 2026), but the page cites a July 2026 study that only Claude among contemporary models used em dashes more than professional writers. It also notes that forced dash suppression creates its own comma-and-period monotony. Its "Ineffective indicators" section warns against penalizing perfect grammar, formal prose, or isolated transition words.

---

## Countable slop tells (for a script)

Count case-insensitively on prose only. Strip fenced code blocks, inline code and URLs first. Report raw counts and the rate per 100 words. Tags: **[S]** structural (weight 2), **[L]** lexical (weight 1), **[P]** punctuation or format (weight 1).

1. **[P] Em dash** `—`, and spaced dash substitutes ` – `, ` - `, ` -- ` between words. Wikipedia, WP:AIDASH.
2. **[S] Negative parallelism:** `\bnot (just|only|merely)\b[^.]{0,60}\bbut( also)?\b`, `\b(it's|it is|this is|that's) not\b[^.]{0,40}[.,;]\s*(it's|it is)\b`, `\bisn't\b[^.]{0,40}, it's\b`, `\b\w+ rather than (just |simply )?\w+`. Wikipedia, WP:AIPARALLEL.
3. **[S] Trailing participle significance clause:** `,\s+(highlighting|underscoring|emphasizing|reflecting|symbolizing|showcasing|ensuring|fostering|cultivating|contributing to|enhancing|making it)\b`. Wikipedia, WP:SUPERFICIAL.
4. **[L] AI vocabulary.** Count each hit; a cluster is the signal. `additionally` (sentence-initial), `align(s|ed)? with`, `bolster(ed)?`, `crucial`, `deep dive`, `delve`, `enduring`, `enhance`, `foster(ing)?`, `garner`, `highlight(s|ing)?` (verb), `interplay`, `intricate|intricacies`, `landscape`, `meticulous(ly)?`, `pivotal`, `robust`, `showcas(e|es|ing)`, `tapestry`, `testament`, `underscor(e|es|ing)`, `valuable`, `vibrant`, `seamless(ly)?`, `leverage`, `multifaceted`, `quietly`, `utilize`. Wikipedia, WP:AIVOCAB. The mid-2026 list is flagged "unreliable source?" there, so give it lower confidence.
5. **[L] Copula avoidance:** `\b(serves|stands|functions|operates) as\b`, `\bboasts\b`, `\b(features|offers) an?\b` used to mean "has". Wikipedia, WP:AINOCOPULA.
6. **[S] Chatbot residue:** `I hope this helps`, `let me know`, `certainly!`, `of course!`, `great question`, `you're absolutely right`, `would you like`, `here is (a|an|the)\b`, `here's (a|an|the|what|how|why)\b`. Wikipedia, WP:COLLABCOMM.
7. **[L] Throat-clearing and filler:** `it('s| is) (worth noting|important to note)`, `note that`, `in order to`, `let's dive in`, `at its core`, `in today's`, `when it comes to`, `the (real|key) (thing|takeaway)`, `simply`, `just` (as a softener), `easily`, `basically`, `please` (in instructions). Google "simply/easy/please", Microsoft "Prune every excess word".
8. **[S] Closing summary or verdict:** a paragraph or passage that opens with `In conclusion|In summary|Overall,|Ultimately,|In short,`. Wikipedia "Outline-like conclusions", humanizer §2.
9. **[L] Stacked hedges:** `\b(could|may|might) (potentially|possibly|perhaps)\b`, `\barguably\b`. Humanizer §9.
10. **[L] Vague attribution:** `\b(experts|studies|research|industry (reports|observers)|many developers) (say|show|suggest|believe|agree)\b`. Wikipedia, "Vague attributions".
11. **[P] Bold-label list items:** `^\s*([-*]|\d+\.)\s+\*\*[^*]{1,40}:?\*\*:?` (count lines). Wikipedia Style, "inline-header vertical lists".
12. **[P] Title Case headings:** a Markdown heading in which 3 or more words of 4+ letters are capitalized and are not the first word. Exclude known proper nouns with an allowlist. Wikipedia Style, Google and Microsoft sentence case.
13. **[P] Emoji** at the start of a heading or list item: `^(#+\s*|\s*[-*]\s*)\p{Extended_Pictographic}`. Wikipedia Style.
14. **[P] Curly quotes or apostrophes** in Markdown prose: `[“”‘’]`. Wikipedia Style. Weak alone.
15. **[S] Self-answered rhetorical question:** `\?\s+[A-Z][^.?!]{0,40}\.` where the question has 6 words or fewer ("The result? Faster builds."). stop-slop and humanizer.
16. **[S] Rule-of-three padding (approximate):** `\b\w+, \w+,? and \w+\b` adjective or noun triads. Count, but have a human confirm. The regex is noisy. Wikipedia, WP:RO3.
17. **[P] Overcorrection signal (rhythm):** standard deviation of sentence length below 4 words across 6 or more sentences, or no commas, colons or parentheses at all in 150+ words. Wikipedia WP:AIDASH note on dash suppression.

Don't count these. Wikipedia lists them as ineffective indicators: perfect grammar, formal register, an isolated transition word, or the mere presence of citations.

---

## Source list

- Google developer documentation style guide, highlights (last updated 2026-10-09, CC BY 4.0): https://developers.google.com/style/highlights. The word list is at https://developers.google.com/style/word-list.
- Microsoft Writing Style Guide, top 10 tips for style and voice: https://learn.microsoft.com/en-us/style-guide/top-10-tips-style-voice
- Plain language. plainlanguage.gov now redirects to digital.gov: https://digital.gov/guides/plain-language and https://digital.gov/guides/plain-language/writing. The page says the original PlainLanguage.gov content, including the Federal Plain Language Guidelines, is archived in a GitHub repository. I did not open the archive.
- Diátaxis: https://diataxis.fr/ and https://diataxis.fr/quality/
- Write the Docs, documentation principles: https://www.writethedocs.org/guide/writing/docs-principles/
- Wikipedia, Signs of AI writing: https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing, with the Style subpage at https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing/Style

Verification. I read the Google highlights, the Microsoft top-10 tips, the digital.gov writing guide, the Write the Docs principles, the Diátaxis home page and the main Wikipedia page in the browser on 2026-12-17. I did not open the Diátaxis quality page, the Wikipedia Style subpage, the Google word list, ASD-STE100 or ISO 24495. Claims about them come from the linking pages or the vetted skills.
