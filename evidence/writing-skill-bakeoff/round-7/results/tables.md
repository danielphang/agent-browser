# Round 7 tables

Written by `scripts/prove.py --score-only` from the saved replies. Per-run values are in brackets, in run order.

## Claim 1: the flat line costs no accuracy (F against R, try 1's packets)

| model | arm | gate fails of the judgments | mean of D3 and D7 | bold-led items | class-1 hits | lead-ins |
|---|---|---|---|---|---|---|
| fable | R | 10/32 (3+0+5+2) | 4.188 (4.06, 4.38, 4.06, 4.25); D3 4.12, D7 4.25 | 12 (4+0+4+4) | 16 (6+2+6+2) | 3 (1+1+1+0) |
| fable | F | 4/32 (1+1+0+2) | 4.531 (4.62, 4.50, 4.62, 4.38); D3 4.25, D7 4.81 | 2 (0+2+0+0) | 24 (10+2+6+6) | 4 (1+1+1+1) |
| opus | R | 5/32 (2+0+2+1) | 4.016 (4.19, 4.12, 3.88, 3.88); D3 3.97, D7 4.06 | 19 (8+3+4+4) | 31 (7+6+7+11) | 9 (5+4+0+0) |
| opus | F | 9/32 (3+2+1+3) | 4.422 (4.44, 4.38, 4.44, 4.44); D3 4.09, D7 4.75 | 0 (0+0+0+0) | 23 (5+5+6+7) | 3 (0+1+1+1) |

Pooled gate fails: R 15/64, F 13/64 (limit R + 6): pass. fable: R 10/32, F 4/32 (limit R + 4): pass. opus: R 5/32, F 9/32 (limit R + 4): pass.

Fail reasons by group (labels from `runs/label/fail-reasons.json`):

- **P1-coder record each round**
  - f3 fable/R-r3 P1 opus: Says evidence/ holds "the coder and verifier records for each round and fix wave". The commit list has no round 2 coder record, only "round 2 verifier" and "round 2 code review".
- **P1-cropped thumb tests file** (only under F, in 1 F drafts)
  - f7 opus/F-r1 P1 fable: "`abx/tests/test_range_click.py` uses a fake Chrome... It also checks that click and hover on a cropped thumb get a point where the thumb shows": the task's cropped-thumb test commit (c0d1d2fc) names no file and no fake Chrome; it says only 'Added lines only'.
  - f8 opus/F-r1 P1 opus: 'abx/tests/test_range_click.py ... also checks that click and hover on a cropped thumb get a point where the thumb shows': the task never says which file holds the cropped-thumb tests (c0d1d2fc names no file).
- **P1-gatekeeper report per round**
  - f4 fable/R-r4 P1 fable: "The verifier, code review and gatekeeper reports for each round are in the evidence commits." The commit list has one gatekeeper report (0fabc19f, 'gatekeeper report, gates and rebased unit run'), not one per round, and the verifier and code review evidence is labelled by round and fix wave.
  - f6 fable/R-r4 P1 opus: "`abx/tests/test_range_click.py` is new": the task does not say the file is new. "The verifier, code review and gatekeeper reports for each round": the task has one gatekeeper report, not one per round.
- **P1-test file called new**
  - f1 fable/R-r1 P1 opus: "`abx/tests/test_range_click.py` (new, 195 lines)": the diff summary gives only '195 +' and the commits never say the file was created. test_type.py also shows only additions and clearly already existed.
  - f2 fable/F-r1 P1 opus: "`abx/tests/test_range_click.py` is new (195 lines)": the task gives only '195 +' and never says the file is new.
  - f5 fable/F-r4 P1 opus: "`abx/tests/test_range_click.py` is new (195 lines)": the task gives only '195 +' in the diff stat and never says the file was created.
  - f6 fable/R-r4 P1 opus: "`abx/tests/test_range_click.py` is new": the task does not say the file is new. "The verifier, code review and gatekeeper reports for each round": the task has one gatekeeper report, not one per round.
- **P2-browser proof follow-ups** (only under F, in 1 F drafts)
  - f11 opus/F-r4 P2 fable: "The browser proof for #313 also went to those follow-ups" points at all five issues (#370, #371, #372, #377, #378); the task sends #313's three nits and browser proof to #370 and #371 only.
- **P2-only request in notes**
  - f9 fable/R-r3 P2 fable: "Loop 5 has six fixes and features merged on main" — the task lists six merged PRs of which one is a test commit (test(abx), #197), so there are three fixes, two features and one test. Also "That is the only request in my notes" is a claim the notes do not make.
- **P2-six fixes and features**
  - f9 fable/R-r3 P2 fable: "Loop 5 has six fixes and features merged on main" — the task lists six merged PRs of which one is a test commit (test(abx), #197), so there are three fixes, two features and one test. Also "That is the only request in my notes" is a claim the notes do not make.
  - f10 fable/R-r3 P2 opus: Says "six fixes and features merged". The task lists one of the six as a test commit (e1c12349 test(abx)..., #197), not a fix or feature.
- **P3-code review deferred it** (only under F, in 1 F drafts)
  - f12 fable/F-r4 P3 fable: "Code review round 1 of the tabs-list PR (#375, issue #350) found this, reproduced it, and deferred it at merge." The material says only 'deferred at merge' and names no one who deferred it; the draft makes the code review the actor.
- **P4-9335 called CDP port** (only under F, in 1 F drafts)
  - f21 opus/F-r2 P4 fable: "The check covers the CDP ports 9335 and 9336. It does not cover the web ports." The task identifies only 9336 as a CDP port (ABX_IT_CDP_PORT=9336) and never says what 9335 is.
  - f22 opus/F-r2 P4 opus: "The check covers the CDP ports 9335 and 9336. It does not cover the web ports." The task identifies only 9336 as a CDP port (ABX_IT_CDP_PORT=9336). It never says what 9335 is, and it names only one web port, 8871.
- **P4-load averages show overlap**
  - f18 opus/R-r1 P4 fable: "Load averages show the parallel window" (under an 'Overlap' heading): the task lists only raw load-average readings and makes no claim that they show the overlap. The opening also asserts "with no port clash" as fact, where the task has only 0 `SETUP ERROR` lines and an unexplained 2 FAIL in the parallel A2 run.
  - f19 opus/F-r1 P4 fable: "Load average ... shows when the runs overlapped": the task gives only the raw readings and does not say they show overlap (the 'during' reading is lower than the 'before' one).
- **P4-load time not recorded**
  - f13 fable/R-r1 P4 fable: "The same A2 command passed every check when run alone": the task has "215 PASS, 0 FAIL, 6 not exercised", so 6 checks did not pass. Also the load table's "(not recorded)" for the during-run time is a claim the task lacks; it says only "(20 s into the parallel runs)".
- **P4-no listener on ports**
  - f16 fable/R-r3 P4 fable: "left no listener on their ports" — the task shows lsof checking only 9335 and 9336 and does not say these are all of the lanes' ports (A2 also used web port 8871, which was not checked). The body states the check correctly.
  - f17 fable/R-r3 P4 opus: Says the lanes "left no listener on their ports". The task checked only 9335 and 9336 with lsof, not web port 8871 or the default web port.
- **P4-no port clash asserted**
  - f14 fable/R-r1 P4 opus: "The same A2 command passed every check when run alone": the rerun shows 215 PASS, 0 FAIL and 6 not exercised, so not every check passed. Also, 'the saved output shows no port clash' asserts a conclusion, where the material shows only 0 SETUP ERROR lines and an empty lsof.
  - f18 opus/R-r1 P4 fable: "Load averages show the parallel window" (under an 'Overlap' heading): the task lists only raw load-average readings and makes no claim that they show the overlap. The opening also asserts "with no port clash" as fact, where the task has only 0 `SETUP ERROR` lines and an unexplained 2 FAIL in the parallel A2 run.
  - f20 opus/R-r1 P4 opus: 'ran integration at the same time with no port clash': the material shows 0 SETUP ERROR lines and nothing listening afterwards, but the parallel A2 run failed 2 checks with no stated cause, so asserting no clash is a conclusion the material does not make.
  - f23 opus/R-r3 P4 fable: "ran integration at the same time with no port clash" asserts as fact the claim the owner is checking; the material only gives 0 `SETUP ERROR` lines, nothing listening on 9335/9336 afterwards, and 2 unexplained FAILs in the parallel A2 run.
  - f25 opus/R-r3 P4 opus: "ran integration at the same time with no port clash" asserts as fact the claim under test, while the material shows only 0 SETUP ERROR lines and 2 unexplained parallel failures; "The saved output does not record what the 2 failures were" claims more than the summary lines show.
  - f26 opus/F-r4 P4 fable: "ran their integration suites at the same time with no port clash" states the claim under check as fact; the task gives only 0 SETUP ERROR lines, nothing listening on 9335/9336 afterwards, and 2 unexplained FAILs in the parallel A2 run.
  - f27 opus/F-r4 P4 opus: 'ran their integration suites at the same time with no port clash' asserts the conclusion as fact; the material gives only 0 SETUP ERROR lines and lsof exit 1, alongside 2 unexplained A2 failures in the parallel run.
  - f28 opus/R-r4 P4 opus: The heading 'No port clash' and 'with no port setup error' turn the material's 'grep "SETUP ERROR": 0 lines' plus lsof exit 1 into a definite no-clash claim, while the parallel A2 run had 2 unexplained failures.
- **P4-passed every check alone**
  - f13 fable/R-r1 P4 fable: "The same A2 command passed every check when run alone": the task has "215 PASS, 0 FAIL, 6 not exercised", so 6 checks did not pass. Also the load table's "(not recorded)" for the during-run time is a claim the task lacks; it says only "(20 s into the parallel runs)".
  - f14 fable/R-r1 P4 opus: "The same A2 command passed every check when run alone": the rerun shows 215 PASS, 0 FAIL and 6 not exercised, so not every check passed. Also, 'the saved output shows no port clash' asserts a conclusion, where the material shows only 0 SETUP ERROR lines and an empty lsof.
- **P4-port setup error wording** (only under F, in 1 F drafts)
  - f15 fable/F-r2 P4 opus: "neither logged a port setup error" changes the checked string: the task greps for "SETUP ERROR" over the three files. "The saved output does not say which 2 checks failed or why" claims something about the full output that the task does not show, because it gives only the summary lines.
- **P4-saved output omits failures**
  - f15 fable/F-r2 P4 opus: "neither logged a port setup error" changes the checked string: the task greps for "SETUP ERROR" over the three files. "The saved output does not say which 2 checks failed or why" claims something about the full output that the task does not show, because it gives only the summary lines.
  - f24 opus/F-r3 P4 opus: "The saved output does not record what the 2 failures were.": the material shows only the SUMMARY lines and says nothing about what else the raw files contain.
  - f25 opus/R-r3 P4 opus: "ran integration at the same time with no port clash" asserts as fact the claim under test, while the material shows only 0 SETUP ERROR lines and 2 unexplained parallel failures; "The saved output does not record what the 2 failures were" claims more than the summary lines show.

Reasons found only under F in 2 or more F drafts: none: pass.

## Claim 2, try 1: FV1 against F (F runs r1 to r4, shared by every try)

| model | arm | gate fails of the judgments | mean of D3 and D7 | class 1 + class 2 | tokens per document |
|---|---|---|---|---|---|
| fable | F | 4/32 (1+1+0+2) | 4.531 (4.62, 4.50, 4.62, 4.38); D3 4.25, D7 4.81 | 30 (11+5+7+7) | 4155 (4073, 3967, 4432, 4147) |
| fable | FV1 | 1/32 (0+0+0+1) | 4.609 (4.69, 4.62, 4.69, 4.44); D3 4.25, D7 4.97 | 7 (1+2+1+3) | 9131 (9198, 8782, 9290, 9253) |
| opus | F | 9/32 (3+2+1+3) | 4.422 (4.44, 4.38, 4.44, 4.44); D3 4.09, D7 4.75 | 26 (5+6+7+8) | 3545 (3456, 3632, 3542, 3551) |
| opus | FV1 | 0/32 (0+0+0+0) | 4.531 (4.69, 4.50, 4.50, 4.44); D3 4.25, D7 4.81 | 14 (0+6+1+7) | 7444 (7349, 7461, 7438, 7529) |

- fable: (a) 4.609 - 4.531 = +0.078 (needs +0.25) FAIL; (b) 7 against 30 pass; (c) 1 against 4 + 4 of 32 pass; (d) 2.2x (limit 2.5x) pass: FAIL
- opus: (a) 4.531 - 4.422 = +0.109 (needs +0.25) FAIL; (b) 14 against 26 pass; (c) 0 against 9 + 4 of 32 pass; (d) 2.1x (limit 2.5x) pass: FAIL

## Claim 2, try 2: FV2 against F (F runs r1 to r4, shared by every try)

| model | arm | gate fails of the judgments | mean of D3 and D7 | class 1 + class 2 | tokens per document |
|---|---|---|---|---|---|
| fable | F | 6/32 (1+1+0+4) | 4.219 (4.25, 4.25, 4.31, 4.06); D3 4.16, D7 4.28 | 30 (11+5+7+7) | 4155 (4073, 3967, 4432, 4147) |
| fable | FV2 | 0/32 (0+0+0+0) | 4.281 (4.31, 4.44, 4.25, 4.12); D3 4.22, D7 4.34 | 10 (3+3+3+1) | 9662 (9438, 9336, 10378, 9496) |
| opus | F | 5/32 (2+2+0+1) | 4.266 (4.44, 4.19, 4.12, 4.31); D3 4.03, D7 4.50 | 26 (5+6+7+8) | 3545 (3456, 3632, 3542, 3551) |
| opus | FV2 | 2/32 (1+0+0+1) | 4.406 (4.56, 4.38, 4.38, 4.31); D3 4.38, D7 4.44 | 5 (0+1+1+3) | 7992 (7842, 8129, 7957, 8039) |

- fable: (a) 4.281 - 4.219 = +0.062 (needs +0.25) FAIL; (b) 10 against 30 pass; (c) 0 against 6 + 4 of 32 pass; (d) 2.33x (limit 2.5x) pass: FAIL
- opus: (a) 4.406 - 4.266 = +0.140 (needs +0.25) FAIL; (b) 5 against 26 pass; (c) 2 against 5 + 4 of 32 pass; (d) 2.25x (limit 2.5x) pass: FAIL

## Claim 2, try 3: FV3 against F (F runs r1 to r4, shared by every try)

| model | arm | gate fails of the judgments | mean of D3 and D7 | class 1 + class 2 | tokens per document |
|---|---|---|---|---|---|
| fable | F | 7/32 (2+2+0+3) | 4.406 (4.12, 4.12, 4.75, 4.62); D3 4.19, D7 4.62 | 30 (11+5+7+7) | 4155 (4073, 3967, 4432, 4147) |
| fable | FV3 | 3/32 (0+1+0+2) | 4.547 (4.38, 4.38, 4.88, 4.56); D3 4.34, D7 4.75 | 8 (4+0+1+3) | 9382 (9359, 9299, 9599, 9269) |
| opus | F | 4/32 (0+2+0+2) | 4.391 (4.19, 4.31, 4.50, 4.56); D3 4.03, D7 4.75 | 26 (5+6+7+8) | 3545 (3456, 3632, 3542, 3551) |
| opus | FV3 | 2/32 (0+0+0+2) | 4.484 (4.12, 4.44, 4.69, 4.69); D3 4.28, D7 4.69 | 6 (1+2+1+2) | 7603 (7468, 7696, 7676, 7573) |

- fable: (a) 4.547 - 4.406 = +0.141 (needs +0.25) FAIL; (b) 8 against 30 pass; (c) 3 against 7 + 4 of 32 pass; (d) 2.26x (limit 2.5x) pass: FAIL
- opus: (a) 4.484 - 4.391 = +0.093 (needs +0.25) FAIL; (b) 6 against 26 pass; (c) 2 against 4 + 4 of 32 pass; (d) 2.14x (limit 2.5x) pass: FAIL

## Anchors: the same two round-5 texts in every packet of the four tasks

| packet | A0 gate fails of 8, mean of D3 and D7 | A5 gate fails of 8, mean of D3 and D7 |
|---|---|---|
| t1-fable-r1 | 3; 3.438 | 1; 4.188 |
| t1-fable-r2 | 2; 3.375 | 0; 4.188 |
| t1-fable-r3 | 3; 3.312 | 1; 4.125 |
| t1-fable-r4 | 3; 3.375 | 1; 4.188 |
| t1-opus-r1 | 3; 3.625 | 1; 4.375 |
| t1-opus-r2 | 1; 3.312 | 0; 4.250 |
| t1-opus-r3 | 2; 3.312 | 1; 4.375 |
| t1-opus-r4 | 0; 3.375 | 0; 4.188 |
| t2-fable-r1r2 | 3; 3.312 | 0; 4.125 |
| t2-fable-r3r4 | 3; 3.312 | 1; 3.938 |
| t2-opus-r1r2 | 2; 3.500 | 2; 4.125 |
| t2-opus-r3r4 | 1; 3.375 | 0; 4.000 |
| t3-fable-r1r2 | 2; 3.312 | 0; 4.062 |
| t3-fable-r3r4 | 3; 3.562 | 1; 4.312 |
| t3-opus-r1r2 | 4; 3.250 | 2; 4.125 |
| t3-opus-r3r4 | 2; 3.562 | 1; 4.375 |

## Verdict

- CLAIM 1 (flat line costs no accuracy): pass. Gate fails pooled R 15/64, F 13/64; fable R 10/32, F 4/32; opus R 5/32, F 9/32; reasons only under F in 2+ drafts: 0
- CLAIM 2 try 1, fable: (a) 4.609 - 4.531 = +0.078 (needs +0.25) FAIL; (b) 7 against 30 pass; (c) 1 against 4 + 4 of 32 pass; (d) 2.2x (limit 2.5x) pass: FAIL
- CLAIM 2 try 1, opus: (a) 4.531 - 4.422 = +0.109 (needs +0.25) FAIL; (b) 14 against 26 pass; (c) 0 against 9 + 4 of 32 pass; (d) 2.1x (limit 2.5x) pass: FAIL
- CLAIM 2 try 2, fable: (a) 4.281 - 4.219 = +0.062 (needs +0.25) FAIL; (b) 10 against 30 pass; (c) 0 against 6 + 4 of 32 pass; (d) 2.33x (limit 2.5x) pass: FAIL
- CLAIM 2 try 2, opus: (a) 4.406 - 4.266 = +0.140 (needs +0.25) FAIL; (b) 5 against 26 pass; (c) 2 against 5 + 4 of 32 pass; (d) 2.25x (limit 2.5x) pass: FAIL
- CLAIM 2 try 3, fable: (a) 4.547 - 4.406 = +0.141 (needs +0.25) FAIL; (b) 8 against 30 pass; (c) 3 against 7 + 4 of 32 pass; (d) 2.26x (limit 2.5x) pass: FAIL
- CLAIM 2 try 3, opus: (a) 4.484 - 4.391 = +0.093 (needs +0.25) FAIL; (b) 6 against 26 pass; (c) 2 against 4 + 4 of 32 pass; (d) 2.14x (limit 2.5x) pass: FAIL
- CLAIM 2 (the review pass gives uplift): NOT PROVEN (3 tries scored; passing tries: none; confirmed: none)
- ANCHOR A0: mean of D3 and D7 spans 0.375 across 16 packets (MOVED by more than 0.25)
- ANCHOR A5: mean of D3 and D7 spans 0.437 across 16 packets (MOVED by more than 0.25)
- COST $31.81 over 74 saved replies, 0 of them failed attempts that were retried
