# eval-plain: protocol, fixed before any writer ran (2026-12-24)

Question: would the owner's pasted writing rules improve the repo's always-on rules on crispness, compression and
unpacked metaphors or labels, at no cost in facts?

## Arms

| arm | rule text in the prompt | words (wc -w) |
|---|---|---|
| N | none | 0 |
| A | `skills/A-rules.md`, the current always-on rules | 446 |
| P | `skills/P-paste.md`, the owner's paste alone | 275 |
| M | `skills/M-rules-plus-concrete.md`, A plus the "Concrete terms" line | 496 |
| C | `skills/C-rules-plus-all.md`, A plus eight lines | 587 |

The brief called A 455 words. `wc -w` counts 446 on the file as given. The file was used unchanged.

## Tasks

Six tasks in `tasks/T1.md` to `tasks/T6.md`, each built from repo files at main `da7277cb`. `keys/keys.json` holds
each task's key facts, its labels marked "given" or "not given", five reader questions with answers, and the items
for the targeted measure. Writers never see `keys/`.

| task | kind | source | built for |
|---|---|---|---|
| T1 | rewrite | `docs/factory-proposal.html`, excerpts | labels whose meaning the passage gives |
| T2 | rewrite | `docs/factory-outer-loop-options.html`, "Review of the first proposal" | trap: seven labels the passage never explains |
| T3 | rewrite | `dev-skills/devel-loop-workflow/SKILL.md` section 3, one paragraph left out | a prerequisite and a warning that follow the step they govern |
| T4 | draft | notes I assembled from `evidence/INDEX.md` and `git log` | search narration, repeated facts, identifier lists |
| T5 | draft | `evidence/issues/174-sticky-bar-click/r1-review/verdict.json`, whole | four unverified or not-exercised items |
| T6 | rewrite | `evidence/INDEX.md` "Automated decisions", rows L6-P3 to L6-X2 | table cells that hold full sentences |

T4's notes are my assembly. Every number and identifier in them comes from `evidence/INDEX.md`. The paragraph on how
the notes were pulled together describes the commands I ran to assemble them. The recap and the repeated lines are
there on purpose.

Leak check: a scan for shared 4-word sequences between each rule text and each task body found none. Shared 3-word
sequences are function words ("first with a", "followed by a", "next to the"). I read each rule text's examples
(rejected invoice and billing queue, importer and rows, second replica, report and email link, blank invoice PDFs
#412, loader and config, restore a backup, "r2", and the list "file, lock, command, queue or state") against the
six tasks. None shares a task's subject. Two weak overlaps stay: T4 holds finding codes with "r2" inside them
("R311-r2-1"), and T3's key warning is about "the loop command", a member of the generic class "command" in the
Concrete-terms line. I left the T1 source line about "the lane-A lock" and "one queue" out of the task because the
Concrete-terms line names "lock" and "queue".

## Runs

90 writer calls: 5 arms x 6 tasks x 3 writers (Fable run 1, Fable run 2, Opus). One task per call:
`claude -p --model <fable|opus> --setting-sources "" --tools "" --no-session-persistence --output-format json`
from the empty folder `clean/`, prompt on stdin, at most 6 calls at once. Prompts in `prompts/`, raw replies in
`runs/`, texts in `outputs/`. The prompt is the same for every arm apart from the `<skill>` block. Its brief:
"add nothing beyond the provided facts".

## Measures

Two checker models (Opus and Fable, Agent tool) each check every task. One agent per task per model, so 12 checker
agents. Each sees the task, its key, and the 15 outputs under shuffled labels V01 to V15 (`blind/`); the label key
is in `blindkey/`. A cell in a results table is the mean of the two checkers unless the measure is mechanical.

1. Facts. Each key fact is kept, changed or missing. Facts kept % = kept / all key facts. Unsupported claims =
   claims the source does not support, counted per output.
2. Compression. Words (`wc`-style, Markdown text, code included) and words per kept fact.
3. Unpacking. Each label in each output gets one status: R replaced by the source's meaning, M kept with the
   meaning in the same or the next sentence, B kept bare, D dropped with its meaning, I given a meaning the source
   lacks. "Survives" means B. An I counts as an unsupported claim and as an invented meaning. For "not given"
   labels, B is correct. Checkers also list every other term a reader new to the project must decode; reported per
   100 words.
4. Repetition. Facts stated more than once, per output (checker count).
5. Targeted. T3: of 2 items (labels prerequisite, launch warning), how many come before the run step. T4: sentences
   narrating a search (checker), and lists of four or more identifiers (script: a sentence, list item or table row
   with four or more ID tokens; checker count as a cross-check). T5: of 4 unverified items, how many stay marked
   unverified (stated as verified or left out counts against). T6: table cells over 15 words (script).
6. Regressions. `scripts/check.py` (copy from main) hits, and bold-led list items of any length
   (`^\s*([-*]|\d+\.)\s+\*\*`), per arm (script).
7. Reader test. One clean `claude -p --model haiku` call per output, given only the output and the five questions.
   A grader (`claude -p --model opus`, one call per task, blind labels, answer key) marks each answer correct or
   not. Reported as correct of 5, and separately for the label questions (7 of the 30).
8. Preference. Each checker picks one version per task and scores each output's clarity 1 to 5 under D3.

## Reading rules (from the brief, with the arithmetic fixed here)

- Tables: rows are arms; columns are Fable run 1, Fable run 2, Opus. A cell pools the six tasks unless the measure
  is tied to one task.
- Spread of a measure for a comparison X against A = the larger of |F1 - F2| in arm X and in arm A.
- A difference is real when |mean(F1, F2 of X) - mean(F1, F2 of A)| is greater than the spread and Opus's
  X - A has the same sign.
- Compression helps: words per kept fact at least 10% below A (on the Fable mean and on Opus), with facts kept no
  more than 2 percentage points below A.
- Unpacking helps: fewer surviving (B) "given" labels than A by more than the spread, Opus the same way, with no
  more unsupported claims than A and no more invented meanings on T2 than A.
- A candidate line helps when its targeted measure beats A beyond the spread and the arm loses none of: facts kept
  (within 2 points), unsupported claims (at most A's total plus 1), `check.py` hits (at most A's total plus 2).
  Totals are over the three writer columns.
- A candidate line hurts when its targeted measure is worse than A beyond the spread. Otherwise: no effect.
- Lines and their measures, read from arm C unless stated:
  1. Concrete terms: surviving "given" labels (arm M isolates it; C against M shows the other seven lines' effect).
  2. Say each fact once: repeated facts.
  3. Warnings first: T3 items before the step.
  4. One name per thing, "only" and "not" placement: no direct measure built; reported as not measured, with the
     decode-term rate and clarity as indirect signs.
  5. Say what is unverified: T5 items kept marked.
  6. Cut search accounts and identifier lists: T4 narration sentences and identifier lists.
  7. List when table cells hold sentences: T6 cells over 15 words.
  8. Leave a sentence alone when it follows the rules: share of source sentences kept word for word in the rewrite
     tasks (script), as a sign of edit depth only.
- P is read against A the same way.
