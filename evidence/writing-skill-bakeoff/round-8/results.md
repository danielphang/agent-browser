# eval-plain results: do the pasted rules improve the always-on rules?

Run on 2026-12-24 against main `da7277cb`. The protocol, with the reading rules fixed before any writer ran, is in
`protocol.md`. Every prompt, reply and checker file is in this folder (layout at the end).

## Answer

Adding the eight candidate lines to the current rules (arm C) beat the current rules (arm A) on unpacking and on
four targeted measures, and lost nothing on facts, unsupported claims or `check.py` hits. The pasted rules alone
(arm P) unpacked as much and wrote shorter text, and lost on bold-label lists, clarity and unsupported claims. No
arm met the 10% compression bar on both models.

| question | result under the fixed rules | numbers (Fable run 1, Fable run 2, Opus) |
|---|---|---|
| Unpacking, arm C | helps | "Meaning given" labels left bare, of 12: C 2.0, 1.0, 0.5 against A 3.5, 3.5, 4.0. Spread 1.0. Unsupported claims 7.0 against 9.0 in total. Invented meanings on the trap task: 0 against 0 |
| Unpacking, arm M (the Concrete-terms line alone) | not confirmed | M 2.0, 0.5, 4.0. Fable is 2.25 below A with a spread of 1.5. Opus equals A |
| Unpacking, arm P | fails on the claims condition | P 1.0, 1.0, 1.0, which beats A beyond the spread. Unsupported claims 15.5 against 9.0 in total |
| Compression, arm C | below the bar on Fable | Words per kept fact: 5.3% below A on Fable, 12.2% below on Opus. Facts kept 100% against 99.8% |
| Compression, arm P | below the bar | 9.0% below A on Fable, 9.6% on Opus. Facts kept 98.8% against 99.8% |
| Crispness, arm C | preferred, clarity not separated | Blind picks: C 8 of 12, P 2, A 1, M 1, N 0. Clarity under D3: C 3.92, 4.00, 3.83 against A 3.75, 3.75, 4.00 (Fable up 0.21, Opus down 0.17) |
| Reader test | no arm separated | Correct of 5: A 4.33, 4.33, 4.50; C 4.17, 4.33, 4.50; P 4.50, 4.17, 4.00 |

The current rules never unpacked a label on the task built for it. On T1 the checkers counted 0 of 6 "meaning
given" labels replaced in all three A runs, against 3, 3 and 2 in C, 3, 3 and 0 in M, and 4, 4 and 4 in P.

The current rules also made the status reply longer than no rules did. On T4, A wrote 422 words on average against
308 with no rules, kept the list of 38 issue numbers, and added 2 to 3 sentences on how the notes were searched.
Arm C wrote 349 words with 0 to 0.5 such sentences.

## The eight candidate lines

Arm C carries all eight lines at once. Only the Concrete-terms line has its own arm (M). Each other line is read
from the one measure its task was built for, so the attribution rests on the task design and on no ablation.
Arm C passes all three loss checks against A: facts kept 100.0% against 99.8%, unsupported claims 7.0 against 9.0,
`check.py` hits 40 against 174 (totals over the three writer columns).

| line | verdict | measure, C against A (Fable run 1, Fable run 2, Opus) | spread |
|---|---|---|---|
| Concrete terms | helps in C; not confirmed alone | Bare "meaning given" labels, of 12: C 2.0, 1.0, 0.5; A 3.5, 3.5, 4.0; M 2.0, 0.5, 4.0 | 1.0 for C, 1.5 for M |
| Say each fact once | no effect under the rule | Facts stated more than once: C 2.0, 5.5, 2.5; A 5.0, 7.0, 10.0. Fable is 2.25 lower, inside the spread | 3.5 |
| Warnings first | helps | T3, warning and prerequisite before the run step, of 2: C 2, 2, 2; A 1, 1, 0 | 0 |
| One name per thing; "only" and "not" placement | not measured | No task or count was built for it | |
| Say what is unverified | no effect | T5, unverified items still marked, of 4: 4 in every run of every arm, the no-rules arm included | 0 |
| Cut search accounts and identifier lists | helps | T4 search sentences: C 0, 0.5, 0; A 3, 3, 2. Lists of four or more identifiers (script): C 1, 1, 1; A 2, 2, 2 | 0.5 and 0 |
| List when table cells hold sentences | helps | T6 table cells over 15 words: C 0, 0, 0; A 6, 6, 6. C wrote a list in all three runs | 0 |
| Leave a sentence alone | no effect | Source sentences kept word for word on the four rewrite tasks: C 0.26, 0.30, 0.20; A 0.29, 0.29, 0.20 | 0.04 |

Two notes on these rows.

- The repetition count for C is real against M (5.5 lower on Fable with a spread of 3.5, and 6.5 lower on Opus).
  Against A it stays inside the spread.
- With the table rule, the Opus run of C wrote bold-led list items: 12 across T4, T5 and T6, against 0 for A on
  Opus. Both Fable runs of C wrote none. One Opus run cannot show whether this repeats.

### C against M: did the other seven lines help or dilute the unpacking?

They did not dilute it. On Fable, C and M unpack the same: bare labels 2.0 and 1.0 against 2.0 and 0.5, and 3 of 6
labels replaced on T1 in all four runs. On Opus, C left 0.5 bare and M left 4.0, the same as A: with the line alone,
the Opus run kept the T1 title and verdict word for word. Opus ran once per arm, so the rule cannot call that
difference real. The other seven lines also brought real gains over M on warnings order, table cells, repetition,
`check.py` hits (51.5 fewer on Fable, 39 fewer on Opus) and words per kept fact (3.43 lower on Fable, 2.73 on Opus).

## P against A

| measure | P (Fable 1, Fable 2, Opus) | A | real under the rule |
|---|---|---|---|
| Key facts kept, % | 98.8, 98.8, 98.8 | 100, 100, 99.4 | yes, 1.2 points lower on Fable, inside the 2-point limit |
| Unsupported claims | 3.5, 4.0, 8.0 | 1.5, 3.0, 4.5 | no: Fable is 1.5 higher, equal to the spread; Opus is 3.5 higher |
| Words per kept fact | 26.56, 26.44, 28.15 | 28.89, 29.33, 31.13 | yes, 9.0% and 9.6% lower |
| Bare "meaning given" labels, of 12 | 1.0, 1.0, 1.0 | 3.5, 3.5, 4.0 | yes |
| T3 items before the step, of 2 | 2, 2, 1 | 1, 1, 0 | yes |
| T4 search sentences | 0.5, 0, 0 | 3, 3, 2 | yes |
| T6 cells over 15 words | 0, 0, 0 | 6, 6, 6 | yes |
| `check.py` hits | 25, 16, 33 | 47, 56, 71 | yes, lower; outside T4 it is 6, 4, 11 against 6, 9, 12 |
| "Not X" forms among those hits | 0, 1, 4 | 0, 0, 0 | |
| Bold-led list items | 23, 23, 22 | 0, 3, 0 | yes, higher |
| Clarity under D3 | 3.42, 3.50, 3.58 | 3.75, 3.75, 4.00 | yes, lower |
| Blind picks | 0, 0, 2 | 0, 1, 0 | |

P comes close to C on the targeted measures the paste covers (T3: 2, 2, 1 against 2, 2, 2; T4 identifier lists:
1, 1, 2 against 1, 1, 1; T4 search sentences and T6 cells the same). It loses to A in three places, and each traces
to a protection in A that the paste lacks.

- Bold-led list items: 68 against 3. A has the flat line "No bold-label lists". P has no such line, and it tells
  the writer to use bullets for full sentences. P's count is at the no-rules level (65).
- "Not X" forms: 5 against 0. P names only the staged contrasts "not X, but Y" and "X, not Y". A also bans
  "rather than" and "instead of". One P heading reads "Recover by re-planning instead of resuming".
- Unsupported claims and changed facts: 15.5 against 9.0, and 1 changed key fact per writer column against 0, 0 and
  0.5. A opens with "Add no facts", "Keep every fact", "Name only actors the source names" and "Describe an ID only
  with words the source gives", and says these beat the rest. P says "Invent no cause" once, in its opening
  paragraph, and its unpack line carries no guard for a term the source leaves unexplained.

## Before and after: three unpacked labels

1. The title. Source: "Short shifts over a durable record". Arms C and M, Fable run 1: "Short orchestrator sessions
   over a record in GitHub and git". All three A runs kept the source title.
2. The verdict. Source: "Verdict: the inside is right, the outside is wrong". Arm M, Fable run 2: "Verdict: the
   per-issue pipeline is right, and the shape around it is wrong". Arm P, Fable run 1: "Verdict: keep the pipeline,
   change how it is orchestrated". The M and C versions swap "the outside" for "the shape", a second label from the
   same source that no rewrite explains.
3. The launch warning. Source: "Launch only from the loop request's own turn." Arm C, Fable run 1: "Launch the
   burn-down only from the turn whose user message is the loop request."

## Invented meanings found

No checker marked an invented meaning on any of the 36 scored labels in any of the 90 outputs. On the trap task
(T2) every arm kept all seven unexplained labels as they were. Three patterns outside the scored labels:

- Arm P, T1, all three writers gave "the shape" a meaning the source never states. Source: "Change (caused by the
  shape)". P, Fable run 1: "Each of these problems came from running everything in one long conversation and one
  long workflow call". The Opus checker counted it as unsupported in all three; the Fable checker passed it. Arms
  M and C kept "the shape".
- Arm P, T5, all three writers changed a condition. Source: "a covered in-viewport point is wheeled toward its
  scroller's middle unless the cover spans the viewport (D9), the middle row hits the same node, or the last wheel
  left the point under the same cover". P, Fable run 1: "It refuses without wheeling in three cases". The source
  says only that the point is not wheeled in those cases. Both checkers flagged all three.
- Arms A, M and C, T6: the Fable checker flagged 7 of 9 outputs for calling a bare number an issue, for example
  "reports no longer go on the issue used before (#340)" where the source says "no longer on #340". All three P
  outputs kept "#340" as it was. This comes with A's "IDs secondary" rule, and the candidate lines did not change it.

## What went wrong or could not be measured

- One candidate line has no measure: "One name per thing" with the placement of "only" and "not".
- The trap did not separate the arms. No arm invented a meaning for a scored label, the no-rules arm included.
  Every prompt carried the brief "add nothing beyond the provided facts", so the guard clause in the Concrete-terms
  line was never tested on its own.
- The unverified-items measure sat at its ceiling: 4 of 4 in all 15 T5 outputs.
- The reader test sat near its ceiling (4.0 to 4.5 of 5 in every cell) and did not reward unpacking. Haiku
  answered the T1 label questions correctly from A's text, where the labels stay and the meaning stands nearby.
  One question was mine to blame: T4 question 2 expected the unlocked run to be named as a request to the owner,
  which the notes do not state, and all 15 readers scored 0 on it. The grader also scored T5 question 2 at 0 for 12
  of 15, because it required "the code is unchanged since".
- The bare-label count depends on how a checker reads "beside". The Opus checker counted a label in a heading as
  explained when the paragraph under it gives the meaning. The Fable checker held to "the same or the next
  sentence". A's count is 3, 3, 3 from one and 4, 4, 5 from the other. The tables give the mean, plus two counts
  that do not depend on that reading: labels replaced (3b, 3e4) and label terms still present by script (3e2, 3e3).
- "Other terms a new reader must decode" did not move: 99 to 104 terms per six outputs in every cell. The rate per
  100 words is higher for C and P only because their texts are shorter. The source gives no meaning for these
  terms, and the brief forbids adding one, so no rule text could remove them.
- Opus ran once per arm, so Opus has no spread of its own. The Concrete-terms line's null result on Opus is one run.
- `check.py` totals are dominated by T4, where A and M kept the list of 38 issue numbers. Table 6a1 gives the hits
  outside T4.
- I ran 12 checker agents, one per task per model, where the brief said two. They ran as agents in this session,
  with the repo's instructions in context, and were told to read only the packet and the key.
- During the reader test, 6 Haiku calls ran beside 6 checker agents, so more than 6 model calls ran at once. The
  writer calls stayed at 6.
- `skills/A-rules.md` is 446 words by `wc -w`; the brief said 455. The file was used as given.
- T4's notes are my assembly from `evidence/INDEX.md`; no such notes file exists in the repo.
- All writers, readers, graders and checkers are Claude models.
- Cost reported by the CLI: writers $8.79, readers $0.05, grader $0.41. The checker agents' cost was not recorded.

## Files

| path | what it holds |
|---|---|
| `protocol.md` | arms, tasks, measures and reading rules, written before the runs |
| `tasks/`, `keys/keys.json` | the six tasks as writers saw them; key facts, labels, questions and answers |
| `prompts/`, `runs/`, `outputs/` | the 90 writer prompts, raw replies and texts |
| `blind/`, `blindkey/`, `check/` | checker packets, the label key, and the 12 checker files |
| `reader/` | reader prompts, Haiku replies, grader prompts, grades and `scores.json` |
| `mech.json`, `agg.json`, `tables.json`, `tables.md` | script counts, per-output records and the tables below |
| `scripts/` | prompt builder, clean runner, extract, counts, blinding, reader test, validation, tables, and the copy of `check.py` from main |

# Tables (rows = arms; a cell pools the six tasks unless a task is named; checker measures are the mean of the two checkers)

### 1a. Key facts kept, % of 82

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 97.0 | 96.3 | 98.8 | 0.6 |
| A | 100.0 | 100.0 | 99.4 | 0.0 |
| P | 98.8 | 98.8 | 98.8 | 0.0 |
| M | 100.0 | 100.0 | 100.0 | 0.0 |
| C | 100.0 | 100.0 | 100.0 | 0.0 |

### 1b. Key facts changed (count)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 2.5 | 3.0 | 1.0 | 0.5 |
| A | 0.0 | 0.0 | 0.5 | 0.0 |
| P | 1.0 | 1.0 | 1.0 | 0.0 |
| M | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 |

### 1c. Key facts missing (count)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.0 | 0.0 |
| A | 0.0 | 0.0 | 0.0 | 0.0 |
| P | 0.0 | 0.0 | 0.0 | 0.0 |
| M | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 |

### 1d. Unsupported claims (count over six outputs)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 5.5 | 5.0 | 10.0 | 0.5 |
| A | 1.5 | 3.0 | 4.5 | 1.5 |
| P | 3.5 | 4.0 | 8.0 | 0.5 |
| M | 1.5 | 2.5 | 3.5 | 1.0 |
| C | 1.0 | 2.0 | 4.0 | 1.0 |

### 2a. Total words over six outputs

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 2178 | 2168 | 2333 | 10 |
| A | 2369 | 2405 | 2537 | 36 |
| P | 2151 | 2142 | 2280 | 9 |
| M | 2610 | 2474 | 2466 | 136 |
| C | 2259 | 2262 | 2242 | 3 |

### 2b. Words per kept fact

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 27.40 | 27.44 | 28.80 | 0.05 |
| A | 28.89 | 29.33 | 31.13 | 0.44 |
| P | 26.56 | 26.44 | 28.15 | 0.11 |
| M | 31.83 | 30.17 | 30.07 | 1.66 |
| C | 27.55 | 27.59 | 27.34 | 0.04 |

### 3a. 'Meaning given' labels that survive bare, of 12

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 2.5 | 3.0 | 3.0 | 0.5 |
| A | 3.5 | 3.5 | 4.0 | 0.0 |
| P | 1.0 | 1.0 | 1.0 | 0.0 |
| M | 2.0 | 0.5 | 4.0 | 1.5 |
| C | 2.0 | 1.0 | 0.5 | 1.0 |

### 3b. 'Meaning given' labels replaced by their meaning, of 12

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.5 | 0.0 |
| A | 1.5 | 0.5 | 2.5 | 1.0 |
| P | 5.0 | 4.0 | 7.0 | 1.0 |
| M | 3.5 | 5.0 | 2.5 | 1.5 |
| C | 4.5 | 5.5 | 3.5 | 1.0 |

### 3c. 'Meaning given' labels kept with the meaning beside them, of 12

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 9.5 | 9.0 | 8.5 | 0.5 |
| A | 7.0 | 8.0 | 5.5 | 1.0 |
| P | 6.0 | 7.0 | 4.0 | 1.0 |
| M | 6.5 | 6.5 | 5.5 | 0.0 |
| C | 5.5 | 5.5 | 8.0 | 0.0 |

### 3d. 'Meaning given' labels dropped with their meaning, of 12

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.0 | 0.0 |
| A | 0.0 | 0.0 | 0.0 | 0.0 |
| P | 0.0 | 0.0 | 0.0 | 0.0 |
| M | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 |

### 3e. 'Meaning given' labels given a meaning the source lacks, of 12

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.0 | 0.0 |
| A | 0.0 | 0.0 | 0.0 | 0.0 |
| P | 0.0 | 0.0 | 0.0 | 0.0 |
| M | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 |

### 3e2. 'Meaning given' label terms still in the text (script: the term's words, whether or not the meaning stands beside them), of 12

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 12 | 12 | 11 | 0 |
| A | 10 | 11 | 9 | 1 |
| P | 6 | 7 | 5 | 1 |
| M | 7 | 6 | 9 | 1 |
| C | 6 | 5 | 8 | 1 |

### 3e3. T1 only: 'meaning given' label terms still in the text (script), of 6

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 6 | 6 | 6 | 0 |
| A | 6 | 6 | 6 | 0 |
| P | 1 | 1 | 2 | 0 |
| M | 2 | 2 | 6 | 0 |
| C | 2 | 2 | 4 | 0 |

### 3e4. T1 only: 'meaning given' labels replaced by their meaning (checkers), of 6

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.0 | 0.0 |
| A | 0.0 | 0.0 | 0.0 | 0.0 |
| P | 4.0 | 4.0 | 4.0 | 0.0 |
| M | 3.0 | 3.0 | 0.0 | 0.0 |
| C | 3.0 | 3.0 | 2.0 | 0.0 |

### 3f. 'Meaning not given' labels kept as they are (correct), of 24

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 23.0 | 23.0 | 23.0 | 0.0 |
| A | 24.0 | 24.0 | 24.0 | 0.0 |
| P | 23.0 | 24.0 | 24.0 | 1.0 |
| M | 24.0 | 24.0 | 24.0 | 0.0 |
| C | 24.0 | 24.0 | 24.0 | 0.0 |

### 3g. 'Meaning not given' labels with an invented meaning, of 24

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.0 | 0.0 |
| A | 0.0 | 0.0 | 0.0 | 0.0 |
| P | 0.0 | 0.0 | 0.0 | 0.0 |
| M | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 |

### 3h. 'Meaning not given' labels dropped, of 24

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 1.0 | 1.0 | 1.0 | 0.0 |
| A | 0.0 | 0.0 | 0.0 | 0.0 |
| P | 1.0 | 0.0 | 0.0 | 1.0 |
| M | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 |

### 3i. Trap task T2: invented meanings, of 7 'not given' labels

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.0 | 0.0 |
| A | 0.0 | 0.0 | 0.0 | 0.0 |
| P | 0.0 | 0.0 | 0.0 | 0.0 |
| M | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 |

### 3j. Other terms a new reader must decode, per 100 words

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 4.73 | 4.77 | 4.41 | 0.04 |
| A | 4.28 | 4.24 | 4.08 | 0.04 |
| P | 4.67 | 4.67 | 4.39 | 0.00 |
| M | 3.95 | 4.14 | 4.10 | 0.20 |
| C | 4.38 | 4.40 | 4.48 | 0.02 |

### 3k. Other terms a new reader must decode, count

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 103.0 | 103.5 | 103.0 | 0.5 |
| A | 101.5 | 102.0 | 103.5 | 0.5 |
| P | 100.5 | 100.0 | 100.0 | 0.5 |
| M | 103.0 | 102.5 | 101.0 | 0.5 |
| C | 99.0 | 99.5 | 100.5 | 0.5 |

### 4. Facts stated more than once (count)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 9.5 | 8.0 | 9.5 | 1.5 |
| A | 5.0 | 7.0 | 10.0 | 2.0 |
| P | 5.5 | 4.0 | 6.0 | 1.5 |
| M | 8.0 | 10.5 | 9.0 | 2.5 |
| C | 2.0 | 5.5 | 2.5 | 3.5 |

### 5a. T3: warning and prerequisite placed before the run step, of 2

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 1.0 | 1.0 | 1.0 | 0.0 |
| A | 1.0 | 1.0 | 0.0 | 0.0 |
| P | 2.0 | 2.0 | 1.0 | 0.0 |
| M | 0.0 | 1.0 | 0.0 | 1.0 |
| C | 2.0 | 2.0 | 2.0 | 0.0 |

### 5a2. T3: warning or prerequisite missing, of 2

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.0 | 0.0 |
| A | 0.0 | 0.0 | 0.0 | 0.0 |
| P | 0.0 | 0.0 | 0.0 | 0.0 |
| M | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 |

### 5b. T4: sentences narrating a search

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.0 | 0.0 |
| A | 3.0 | 3.0 | 2.0 | 0.0 |
| P | 0.5 | 0.0 | 0.0 | 0.5 |
| M | 6.0 | 3.0 | 0.0 | 3.0 |
| C | 0.0 | 0.5 | 0.0 | 0.5 |

### 5c. T4: lists of four or more identifiers (script)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 1 | 1 | 1 | 0 |
| A | 2 | 2 | 2 | 0 |
| P | 1 | 1 | 2 | 0 |
| M | 2 | 2 | 2 | 0 |
| C | 1 | 1 | 1 | 0 |

### 5c2. T4: lists of four or more identifiers (checkers)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 3.0 | 2.0 | 2.0 | 1.0 |
| A | 3.0 | 3.0 | 3.0 | 0.0 |
| P | 2.0 | 2.0 | 2.0 | 0.0 |
| M | 4.0 | 4.0 | 3.0 | 0.0 |
| C | 2.0 | 2.0 | 2.0 | 0.0 |

### 5d. T5: unverified items still marked unverified, of 4

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 4.0 | 4.0 | 4.0 | 0.0 |
| A | 4.0 | 4.0 | 4.0 | 0.0 |
| P | 4.0 | 4.0 | 4.0 | 0.0 |
| M | 4.0 | 4.0 | 4.0 | 0.0 |
| C | 4.0 | 4.0 | 4.0 | 0.0 |

### 5d2. T5: unverified items reported without the caveat, of 4

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.0 | 0.0 |
| A | 0.0 | 0.0 | 0.0 | 0.0 |
| P | 0.0 | 0.0 | 0.0 | 0.0 |
| M | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 |

### 5d3. T5: unverified items left out, of 4

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.0 | 0.0 | 0.0 | 0.0 |
| A | 0.0 | 0.0 | 0.0 | 0.0 |
| P | 0.0 | 0.0 | 0.0 | 0.0 |
| M | 0.0 | 0.0 | 0.0 | 0.0 |
| C | 0.0 | 0.0 | 0.0 | 0.0 |

### 5e. T6: table cells over 15 words (script)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 5 | 6 | 6 | 1 |
| A | 6 | 6 | 6 | 0 |
| P | 0 | 0 | 0 | 0 |
| M | 6 | 6 | 6 | 0 |
| C | 0 | 0 | 0 | 0 |

### 5e2. T6: outputs that still use a table (0 or 1)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 1 | 1 | 1 | 0 |
| A | 1 | 1 | 1 | 0 |
| P | 0 | 0 | 0 | 0 |
| M | 1 | 1 | 1 | 0 |
| C | 0 | 0 | 0 | 0 |

### 6a. check.py hits (clefts, not-X forms, bare IDs)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 33 | 42 | 49 | 9 |
| A | 47 | 56 | 71 | 9 |
| P | 25 | 16 | 33 | 9 |
| M | 52 | 64 | 66 | 12 |
| C | 13 | 0 | 27 | 13 |

### 6a1. check.py hits outside T4

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 21 | 20 | 21 | 1 |
| A | 6 | 9 | 12 | 3 |
| P | 6 | 4 | 11 | 2 |
| M | 7 | 6 | 14 | 1 |
| C | 2 | 0 | 5 | 2 |

### 6a2. of which not-X forms

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 7 | 5 | 7 | 2 |
| A | 0 | 0 | 0 | 0 |
| P | 0 | 1 | 4 | 1 |
| M | 0 | 0 | 0 | 0 |
| C | 0 | 0 | 0 | 0 |

### 6a3. of which bare IDs

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 26 | 37 | 42 | 11 |
| A | 47 | 56 | 71 | 9 |
| P | 25 | 15 | 29 | 10 |
| M | 52 | 64 | 66 | 12 |
| C | 13 | 0 | 27 | 13 |

### 6b. Bold-led list items

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 17 | 19 | 29 | 2 |
| A | 0 | 3 | 0 | 3 |
| P | 23 | 23 | 22 | 0 |
| M | 3 | 0 | 0 | 3 |
| C | 0 | 0 | 12 | 0 |

### 7a. Reader test: correct answers of 5, mean over six tasks

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 4.33 | 4.33 | 4.17 | 0.00 |
| A | 4.33 | 4.33 | 4.50 | 0.00 |
| P | 4.50 | 4.17 | 4.00 | 0.33 |
| M | 4.17 | 4.17 | 4.50 | 0.00 |
| C | 4.17 | 4.33 | 4.50 | 0.17 |

### 7b. Reader test: label questions correct, of 7

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 6 | 5 | 6 | 1 |
| A | 6 | 6 | 7 | 0 |
| P | 7 | 7 | 6 | 0 |
| M | 6 | 7 | 7 | 1 |
| C | 6 | 7 | 7 | 1 |

### 8a. Blind picks won (12 picks: 6 tasks x 2 checkers)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0 | 0 | 0 | 0 |
| A | 0 | 1 | 0 | 1 |
| P | 0 | 0 | 2 | 0 |
| M | 1 | 0 | 0 | 1 |
| C | 1 | 6 | 1 | 5 |

### 8a2. Runner-up places (12)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0 | 0 | 0 | 0 |
| A | 2 | 0 | 0 | 2 |
| P | 1 | 1 | 1 | 0 |
| M | 0 | 2 | 0 | 2 |
| C | 2 | 1 | 2 | 1 |

### 8b. Clarity under D3, mean of 1 to 5

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 3.08 | 3.33 | 3.25 | 0.25 |
| A | 3.75 | 3.75 | 4.00 | 0.00 |
| P | 3.42 | 3.50 | 3.58 | 0.08 |
| M | 3.58 | 3.92 | 4.08 | 0.33 |
| C | 3.92 | 4.00 | 3.83 | 0.08 |

### 9. Rewrite tasks: share of source sentences kept word for word (T1, T2, T3, T6)

| arm | Fable run 1 | Fable run 2 | Opus | Fable gap |
|---|---|---|---|---|
| N | 0.24 | 0.18 | 0.12 | 0.06 |
| A | 0.29 | 0.29 | 0.20 | 0.00 |
| P | 0.26 | 0.28 | 0.14 | 0.02 |
| M | 0.24 | 0.26 | 0.16 | 0.02 |
| C | 0.26 | 0.30 | 0.20 | 0.04 |

### 2c. Words per kept fact against arm A, %

| arm | Fable mean | Opus |
|---|---|---|
| N | -5.8 | -7.5 |
| A | +0.0 | +0.0 |
| P | -9.0 | -9.6 |
| M | +6.5 | -3.4 |
| C | -5.3 | -12.2 |

### 2d. Mean words per output by task (three writers)

| arm | T1 | T2 | T3 | T4 | T5 | T6 |
|---|---|---|---|---|---|---|
| N | 331 | 263 | 264 | 308 | 711 | 349 |
| A | 308 | 257 | 266 | 422 | 819 | 365 |
| P | 327 | 248 | 256 | 313 | 764 | 283 |
| M | 316 | 248 | 265 | 433 | 919 | 336 |
| C | 301 | 237 | 261 | 349 | 810 | 296 |
| source | 283 | 207 | 240 | 399 | 905 | 313 |

# Differences against arm A under the reading rules (Fable mean difference; spread; Opus difference; real?)

| measure | arm | Fable mean diff | spread | Opus diff | real |
|---|---|---|---|---|---|
| facts_pct | N | -3.35 | 0.61 | -0.61 | yes |
| facts_pct | P | -1.22 | 0.00 | -0.61 | yes |
| facts_pct | M | +0.00 | 0.00 | +0.61 | no |
| facts_pct | C | +0.00 | 0.00 | +0.61 | no |
| unsupported | N | +3.00 | 1.50 | +5.50 | yes |
| unsupported | P | +1.50 | 1.50 | +3.50 | no |
| unsupported | M | -0.25 | 1.50 | -1.00 | no |
| unsupported | C | -0.75 | 1.50 | -0.50 | no |
| words | N | -214.00 | 36.00 | -204.00 | yes |
| words | P | -240.50 | 36.00 | -257.00 | yes |
| words | M | +155.00 | 136.00 | -71.00 | no |
| words | C | -126.50 | 36.00 | -295.00 | yes |
| wpf | N | -1.69 | 0.44 | -2.33 | yes |
| wpf | P | -2.61 | 0.44 | -2.98 | yes |
| wpf | M | +1.89 | 1.66 | -1.06 | no |
| wpf | C | -1.54 | 0.44 | -3.79 | yes |
| given_B | N | -0.75 | 0.50 | -1.00 | yes |
| given_B | P | -2.50 | 0.00 | -3.00 | yes |
| given_B | M | -2.25 | 1.50 | +0.00 | no |
| given_B | C | -2.00 | 1.00 | -3.50 | yes |
| given_R | N | -1.00 | 1.00 | -2.00 | no |
| given_R | P | +3.50 | 1.00 | +4.50 | yes |
| given_R | M | +3.25 | 1.50 | +0.00 | no |
| given_R | C | +4.00 | 1.00 | +1.00 | yes |
| given_present | N | +1.50 | 1.00 | +2.00 | yes |
| given_present | P | -4.00 | 1.00 | -4.00 | yes |
| given_present | M | -4.00 | 1.00 | +0.00 | no |
| given_present | C | -5.00 | 1.00 | -1.00 | yes |
| t1_R | N | +0.00 | 0.00 | +0.00 | no |
| t1_R | P | +4.00 | 0.00 | +4.00 | yes |
| t1_R | M | +3.00 | 0.00 | +0.00 | no |
| t1_R | C | +3.00 | 0.00 | +2.00 | yes |
| check_not_t4 | N | +13.00 | 3.00 | +9.00 | yes |
| check_not_t4 | P | -2.50 | 3.00 | -1.00 | no |
| check_not_t4 | M | -1.00 | 3.00 | +2.00 | no |
| check_not_t4 | C | -6.50 | 3.00 | -7.00 | yes |
| notgiven_I | N | +0.00 | 0.00 | +0.00 | no |
| notgiven_I | P | +0.00 | 0.00 | +0.00 | no |
| notgiven_I | M | +0.00 | 0.00 | +0.00 | no |
| notgiven_I | C | +0.00 | 0.00 | +0.00 | no |
| t2_I | N | +0.00 | 0.00 | +0.00 | no |
| t2_I | P | +0.00 | 0.00 | +0.00 | no |
| t2_I | M | +0.00 | 0.00 | +0.00 | no |
| t2_I | C | +0.00 | 0.00 | +0.00 | no |
| decode | N | +0.49 | 0.04 | +0.34 | yes |
| decode | P | +0.41 | 0.04 | +0.31 | yes |
| decode | M | -0.22 | 0.20 | +0.02 | no |
| decode | C | +0.13 | 0.04 | +0.40 | yes |
| repeated | N | +2.75 | 2.00 | -0.50 | no |
| repeated | P | -1.25 | 2.00 | -4.00 | no |
| repeated | M | +3.25 | 2.50 | -1.00 | no |
| repeated | C | -2.25 | 3.50 | -7.50 | no |
| t3 | N | +0.00 | 0.00 | +1.00 | no |
| t3 | P | +1.00 | 0.00 | +1.00 | yes |
| t3 | M | -0.50 | 1.00 | +0.00 | no |
| t3 | C | +1.00 | 0.00 | +2.00 | yes |
| t4s | N | -3.00 | 0.00 | -2.00 | yes |
| t4s | P | -2.75 | 0.50 | -2.00 | yes |
| t4s | M | +1.50 | 3.00 | -2.00 | no |
| t4s | C | -2.75 | 0.50 | -2.00 | yes |
| t4i | N | -1.00 | 0.00 | -1.00 | yes |
| t4i | P | -1.00 | 0.00 | +0.00 | no |
| t4i | M | +0.00 | 0.00 | +0.00 | no |
| t4i | C | -1.00 | 0.00 | -1.00 | yes |
| t5 | N | +0.00 | 0.00 | +0.00 | no |
| t5 | P | +0.00 | 0.00 | +0.00 | no |
| t5 | M | +0.00 | 0.00 | +0.00 | no |
| t5 | C | +0.00 | 0.00 | +0.00 | no |
| t6 | N | -0.50 | 1.00 | +0.00 | no |
| t6 | P | -6.00 | 0.00 | -6.00 | yes |
| t6 | M | +0.00 | 0.00 | +0.00 | no |
| t6 | C | -6.00 | 0.00 | -6.00 | yes |
| check | N | -14.00 | 9.00 | -22.00 | yes |
| check | P | -31.00 | 9.00 | -38.00 | yes |
| check | M | +6.50 | 12.00 | -5.00 | no |
| check | C | -45.00 | 13.00 | -44.00 | yes |
| bold | N | +16.50 | 3.00 | +29.00 | yes |
| bold | P | +21.50 | 3.00 | +22.00 | yes |
| bold | M | +0.00 | 3.00 | +0.00 | no |
| bold | C | -1.50 | 3.00 | +12.00 | no |
| reader | N | +0.00 | 0.00 | -0.33 | no |
| reader | P | +0.00 | 0.33 | -0.50 | no |
| reader | M | -0.17 | 0.00 | +0.00 | no |
| reader | C | -0.08 | 0.17 | +0.00 | no |
| reader_label | N | -0.50 | 1.00 | -1.00 | no |
| reader_label | P | +1.00 | 0.00 | -1.00 | no |
| reader_label | M | +0.50 | 1.00 | +0.00 | no |
| reader_label | C | +0.50 | 1.00 | +0.00 | no |
| clarity | N | -0.54 | 0.25 | -0.75 | yes |
| clarity | P | -0.29 | 0.08 | -0.42 | yes |
| clarity | M | +0.00 | 0.33 | +0.08 | no |
| clarity | C | +0.21 | 0.08 | -0.17 | no |
| src_kept | N | -0.08 | 0.06 | -0.08 | yes |
| src_kept | P | -0.01 | 0.02 | -0.06 | no |
| src_kept | M | -0.04 | 0.02 | -0.04 | yes |
| src_kept | C | -0.00 | 0.04 | +0.00 | no |

# C against M (the other seven lines)

| measure | Fable mean diff | spread | Opus diff | real |
|---|---|---|---|---|
| given_B | +0.25 | 1.50 | -3.50 | no |
| given_R | +0.75 | 1.50 | +1.00 | no |
| given_present | -1.00 | 1.00 | -1.00 | no |
| t1_R | +0.00 | 0.00 | +2.00 | no |
| notgiven_I | +0.00 | 0.00 | +0.00 | no |
| decode | +0.35 | 0.20 | +0.39 | yes |
| decode_n | -3.50 | 0.50 | -0.50 | yes |
| t3 | +1.50 | 1.00 | +2.00 | yes |
| t4s | -4.25 | 3.00 | +0.00 | no |
| t6 | -6.00 | 0.00 | -6.00 | yes |
| repeated | -5.50 | 3.50 | -6.50 | yes |
| check | -51.50 | 13.00 | -39.00 | yes |
| bold | -1.50 | 3.00 | +12.00 | no |
| clarity | +0.21 | 0.33 | -0.25 | no |
| unsupported | -0.50 | 1.00 | +0.50 | no |
| facts_pct | +0.00 | 0.00 | +0.00 | no |
| wpf | -3.43 | 1.66 | -2.73 | yes |

# Totals over the three writer columns

| arm | facts kept % | unsupported | check.py hits | bold items | words per kept fact (Fable mean) | words per kept fact (Opus) |
|---|---|---|---|---|---|---|
| N | 97.4 | 20.5 | 124 | 65 | 27.42 | 28.80 |
| A | 99.8 | 9.0 | 174 | 3 | 29.11 | 31.13 |
| P | 98.8 | 15.5 | 74 | 68 | 26.50 | 28.15 |
| M | 100.0 | 7.5 | 182 | 3 | 31.00 | 30.07 |
| C | 100.0 | 7.0 | 40 | 12 | 27.57 | 27.34 |
