# #274 Snapshot marks required and invalid fields

## What changed
- `abx/abx/page.py`: `STATES` gains `"required"` and `"invalid"`, before `"focused"`. Chrome already sends both on
  the AX nodes `snapshot` reads; abx dropped them. `_extra` prints only True, `"true"` and `"mixed"`, so
  `invalid: "false"` (Chrome's default) prints nothing. Chrome sends `aria-invalid="spelling"` and `"grammar"` as
  `invalid: "true"`, so those fields print `(invalid)` too (`rf1-coder/v1-ax-raw.txt`). No new CDP method, no new tell.
- `abx/tests/CONTRACT.md`: the `format_snapshot` row lists `required, invalid` before `focused` (fix wave rf1, V2).
- `skills/browser/SKILL.md` and `DESIGN-abx.md` list both states. SKILL.md says what to do when a submit prints `ok`
  with the same `url=`: look for `(invalid)` fields and empty `(required)` ones, fix them, submit again. It also says
  an unticked required box shows `invalid`, and that `(invalid)` shows before any submit too, so it is no sign that
  a click did anything (review fix wave rvf1, RV1).
- Tests (commit 4f572f5c, additions only): two `test_snapshot.py` cases and t_abx check 176 on the new
  `stealth-check/www/required.html`. Review fix wave rvf1 (RV2) drops a node with `invalid: "spelling"`, a token
  Chrome never sends, and the docstring sentence that said it prints nothing.

## Proof it works
On `required.html` (empty required Name, required Email holding `abc`, optional Phone, unticked required box), a
click on Book prints `ok` with the same `url=`, and the page logs `Refused: name email agree`, so Chrome refused the
submit. The next snapshot shows (`r2-verifier/integration-run3.txt` line 114, check 176; 176 PASS, 0 FAIL, exit 0):

```
- textbox "Name" (required, focused) [e…]
- textbox "Email" = "abc" (required, invalid) [e…]
- textbox "Phone" [e…]
- checkbox "I agree" (invalid) [e…]
```

On main the same steps print no state on these lines apart from `(focused)` on Name. The last main-vs-branch run
(`rvf1-verifier/main-vs-branch.txt`, main ce6ca774 vs acfbd773) shows main prints no state the branch lacks; the
lines differ only by the two new words. The unit cases were red on main (`r1-coder/red.txt`) and pass at HEAD
(`r2-review/proof-unit.txt`); the captured-fixture outputs are unchanged. After `git merge origin/main` (already up
to date) the full unit suite passes on macOS, 691 passed (`r1-gatekeeper/rebased-tests.txt`).

## Unproven or not exercised
- Focus checks: the screen was locked in every round (`*/screen-state*.txt`, `com.apple.loginwindow`). The diff
  touches no launch or focus code.
- t_abx.py was last run at b79b86ae (r2-verifier run 3, all pass). Later waves changed only docs, one test and
  evidence; `abx/abx` and `stealth-check` are byte-identical since (`rvf1-verifier/code-unchanged.txt`).
- Flakes seen and not caused here: #149 (r1-coder run 1) and #209 (r2-verifier runs 1 and 2) (`r2-verifier/flakes.txt`).

## Deferred
- #293: reviewer nit R2-1 (round 1 RV4), the wording of `DESIGN-abx.md:112-113`. Docs only.

## Decisions made without you
- Spelling and grammar marks print `(invalid)`. INTENT.md expected them to stay silent; Chrome 158 sends them as
  `"true"`, so the docs were corrected to match Chrome rather than filtering in abx (`rf1-coder/v1-ax-raw.txt`).
- Two test-line changes after the tests commit, each ruled accepted by that round's verifier in `DECISIONS.md`:
  CONTRACT.md:50 (r2 verifier) and the dropped spelling node (rvf1 verifier, `rvf1-verifier/mutation.txt`).
  Gatekeeper record: `r1-gatekeeper/tests-untouched.txt`.
- R2-1 deferred to #293 instead of another fix wave. The r2 verifier's proposed issue about the spelling node was
  not filed: 619fbfaa already removed it.

## Checks
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 4f572f5c with main's page.py, the two new snapshot tests fail because the lines lack (required)/(invalid), 689 others pass | pass | `r1-coder/red.txt` |
| unit suite on the branch at eb8291d5 (691 passed) | pass | `r1-coder/unit.txt` |
| issue proof (unit): AX nodes with required true, invalid "true", "false" and "spelling" print (required) and (invalid) on the first two lines only; Email prints = "abc" (required, invalid, focused) | pass | `r1-coder/unit.txt` |
| integration t_abx.py at eb8291d5 (run 2): 176 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0. Run 1 (integration.txt, same code, docs then uncommitted) was 175 PASS / 1 FAIL: only the #34 wait-popup check, the known flake #149, which this diff does not touch | pass | `r1-coder/integration-2.txt` |
| issue proof (integration, check 176): on www/required.html a click on Book prints ok with url= unchanged, the page logs `Refused: name email agree`, and the next snapshot prints `- textbox "Name" (required, focused)`, `- textbox "Email" = "abc" (required, invalid)`, `- checkbox "I agree" (invalid)` and `- textbox "Phone" [` (PASS in both runs) | pass | `r1-coder/integration-2.txt` |
| issue proof (fixtures): no node in ax_fields/ax_roles/ax_dates.json has required set or invalid other than "false", and their four fixture tests pass untouched | pass | `r1-coder/fixtures-scan.txt` |
| tests-untouched: git diff 4f572f5c -- abx/tests stealth-check/t_abx.py is empty; the tests commit itself only adds lines (69 added, 0 removed) | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-2.txt show com.apple.loginwindow; integration-2.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch regression run | not-exercised | left to the verifier. The coder ran the branch only. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 3f17c22c: 691 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on the branch at 3f17c22c: 176 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0 | pass | `r1-verifier/integration-branch.txt` |
| tests-untouched: no commits touch abx/tests or t_abx.py after tests commit 4f572f5c, no merge commits, and the whole branch diff on those paths has 0 removed lines (49 added); no ruling needed | pass | `r1-verifier/tests-untouched.txt` |
| issue proof (unit): required true / invalid "true" / invalid "false" print (required) and (invalid) on the first two lines only; order before focused | pass | `r1-verifier/proof-unit.txt` |
| issue proof (integration): after a click on Book that Chrome refuses (url unchanged, page logs `Refused: name email agree`), the snapshot prints Name (required, focused), Email = "abc" (required, invalid), I agree (invalid), Phone unmarked: t_abx check 176 PASS and the verifier's own repro on the branch (t_abx check 176 is line 113 of integration-branch.txt) | pass | `r1-verifier/repro-branch.txt` |
| issue proof (fixtures): format_snapshot of ax_dates/ax_fields/ax_roles.json is byte-identical on main ce6ca774 and the branch (78 lines each) | pass | `r1-verifier/fixtures-main-vs-branch.txt` |
| main-vs-branch regression run: same abx steps (open, snapshot, click submit, snapshot) on required.html and the hunt page; the branch output equals main's once the two new state words are removed; main never prints a marker the branch lacks (raw runs: repro-main.txt, repro-branch.txt) | pass | `r1-verifier/main-vs-branch.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-repro.txt show com.apple.loginwindow; integration-branch.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

Findings:
- **V1** (should-fix) The claim that Chrome's "spelling" and "grammar" stay silent is false in real Chrome. Chrome 158 reports aria-invalid=spelling as invalid "true", so the branch prints `- textbox "Notes" = "teh" (invalid)`. The unit test's `invalid: "spelling"` node is a shape Chrome does not send, so it passes without testing real behaviour. The cost is small, because aria-invalid=spelling is rare, but DESIGN-abx.md and the PR state something the raw output contradicts. — ax-raw-hunt.txt: `textbox 'Notes' invalid='true' required=False` for <input aria-invalid=spelling> (hunt.html); repro-branch.txt: `- textbox "Notes" = "teh" (invalid) [e42]`
- **V2** (should-fix) The contract still lists the states as checked, selected, pressed, expanded, disabled, readonly, focused. The code now also prints required and invalid, so the contract no longer says what format_snapshot does. #164 fixed the same drift for readonly in a review fix wave and ruled it in DECISIONS.md. — contract-states.txt

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 4187786c (fix wave rf1): 691 passed | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at 4283f3c7: 176 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0. HEAD 4187786c differs from it by one DESIGN-abx.md line (fixwave-diff.txt); abx/abx, stealth-check and skills are unchanged since 3f17c22c | pass | `rf1-coder/integration.txt` |
| issue proof (integration, check 176): after a click on Book that Chrome refuses (page logs `Refused: name email agree`), the snapshot prints `- textbox "Name" (required, focused)`, `- textbox "Email" = "abc" (required, invalid)`, `- checkbox "I agree" (invalid)` and `- textbox "Phone"` unmarked (line 113) | pass | `rf1-coder/integration.txt` |
| tests-untouched diff since tests commit 4f572f5c at HEAD 4187786c: no merge commits; stealth-check/t_abx.py unchanged; one changed line, abx/tests/CONTRACT.md:50 (4283f3c7, V2: the words `required, invalid,` added to the format_snapshot states list), which awaits the next verifier's ruling in DECISIONS.md | pass | `rf1-coder/tests-diff.txt` |
| main-vs-branch regression run | not-exercised | the fix wave changes no code: fixwave-diff.txt shows abx/abx, stealth-check and skills unchanged since 3f17c22c, where the r1 verifier's main-vs-branch run passed (r1-verifier/main-vs-branch.txt). The next verifier owns the regression run. |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before the integration run; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at HEAD b79b86ae: 691 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at HEAD b79b86ae: run 3 176 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0. Runs 1 and 2 each failed one check, #164 RV1 then #164 V1, both the open flake #209 signature (previous type command's last keyup inside the 300 ms lead pad; the commands themselves picked Banana / typed 'late'); the branch touches no type code. Summary of all three runs in flakes.txt | pass | `r2-verifier/integration-run3.txt` |
| tests-untouched since tests commit 4f572f5c: no merge commits; t_abx.py unchanged; one changed line, abx/tests/CONTRACT.md:50, which adds only the words `required, invalid,` (V2). Ruled accepted in DECISIONS.md by this verifier: the listed order equals page.py STATES word for word (contract-ruling.txt) | pass | `r2-verifier/tests-untouched.txt` |
| issue proof (integration, check 176): after a click on Book that Chrome refuses, the snapshot marks Name (required, focused), Email = "abc" (required, invalid), I agree (invalid), Phone unmarked: PASS in all three runs (line 114), and in this verifier's own repro (compare.py PASS lines, url unchanged, page logs `Refused: name email agree`) | pass | `r2-verifier/main-vs-branch.txt` |
| issue proof (unit): test_required_and_invalid_fields_are_marked and test_required_and_invalid_come_before_focused pass in the green suite | pass | `r2-verifier/unit.txt` |
| issue proof (fixtures): format_snapshot of ax_dates/ax_fields/ax_roles.json byte-identical on main ce6ca774 and branch b79b86ae (78 lines each) | pass | `r2-verifier/fixtures-main-vs-branch.txt` |
| main-vs-branch regression run: same abx steps on required.html, hunt.html and spelling.html (main = git archive of origin/main ce6ca774, throwaway Chromes on 9441/9442, local pages on 127.0.0.1:8811). 141 lines each after dropping uv's one-time venv build on main's first stderr; 33 lines differ, every one only by the added words required/invalid; main prints no state the branch lacks (raw: repro-main.txt, repro-branch.txt; script compare.py) | pass | `r2-verifier/main-vs-branch.txt` |
| V1 fix re-check: DESIGN-abx.md, REPORT.md and the PR body now say aria-invalid spelling/grammar print (invalid); branch HEAD prints `- textbox "Spelling" = "teh" (invalid)` and `- textbox "Grammar" = "he go" (invalid)`, and plain/aria-invalid=false fields stay unmarked; the old `stay silent` claim survives only inside the quoted V1 finding | pass | `r2-verifier/v1-v2-recheck.txt` |
| V2 fix re-check: CONTRACT.md format_snapshot order equals page.py STATES | pass | `r2-verifier/contract-ruling.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt, screen-state-it.txt, screen-state-it2.txt, screen-state-it3.txt show com.apple.loginwindow; integration-run3.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py and the issue's integration proof (check 176)"], "blocking": 0, "should_fix": 3, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at HEAD 7696b6d6: 691 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched since tests commit 4f572f5c: no merge commits; the tests commit only adds lines; one changed line after it (abx/tests/CONTRACT.md:50), ruled accepted in DECISIONS.md:2235 | pass | `r1-review/tests-untouched.txt` |
| integration t_abx.py and the issue's integration proof (check 176) | not-exercised | reviewer role does not take the integration lane; read instead from r2-verifier/integration-run3.txt line 114 (PASS, Name (required, focused), Email = "abc" (required, invalid), I agree (invalid), Phone unmarked, page logs Refused: name email agree) and line 517 (176 PASS, 0 FAIL, exit 0) |

Findings:
- **RV1** (should-fix) The shipped skill still says "an unticked box shows none". With this PR an unticked required checkbox prints `(invalid)` on every snapshot, before any submit: the first snapshot of required.html shows `- checkbox "I agree" (invalid)` and `- textbox "Email" = "abc" (required, invalid)` before the click. An agent that reads the skill and sees `(invalid)` on a box it never touched can take it as a broken page or as proof its last click did something. The new sentence at :138-140 only talks about `(invalid)` after a submit. — findings-quotes.txt (SKILL.md 132-141 and r2-verifier/repro-branch.txt lines 8-20, the pre-click snapshot)
- **RV2** (should-fix) The test's docstring says "A spelling mark is not a refusal" and feeds a node with `invalid: "spelling"` that prints nothing. Chrome 158 never sends that token: aria-invalid=spelling arrives as `invalid: "true"` and prints `(invalid)` (rf1-coder/v1-ax-raw.txt:7-8, v1-snapshot-branch.txt:17,19), which DESIGN-abx.md:111-112 now documents. The Notes case asserts on input the test built and Chrome does not produce, so it pins `_extra`'s literal filter, not anything a user observes, and the docstring tells the next reader the opposite of the documented behaviour (the same misreading V1 caught in the docs). V1 named the node; the fix wave left it. — findings-quotes.txt (test lines 587-602; v1-ax-raw.txt and v1-snapshot-branch.txt Spelling/Grammar lines; DESIGN-abx.md 108-114)
- **RV3** (should-fix) REPORT.md and the PR body still say the CONTRACT.md:50 change awaits the next verifier's ruling, but r2-verifier ruled it (DECISIONS.md:2235). REPORT.md has no r2-verifier table (headings stop at rf1-coder), so the report the merge rule reads omits the round that ruled the test change and ran the latest main-vs-branch run. — findings-quotes.txt (REPORT.md grep lines 9, 37, 85; '### ' headings; PR body line 9)

### rvf1-coder — coder (review fix wave rvf1 after review r1) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (review fix wave rvf1 after review r1)", "failed_checks": [], "not_exercised": ["integration t_abx.py and the issue's integration proof (check 176)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the fix wave (SKILL.md RV1 and test_snapshot.py RV2 on top of 3c9508cb; committed unchanged as 99622279 and 619fbfaa): 691 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| issue proof (unit): test_required_and_invalid_fields_are_marked (Name required true / invalid "false" prints (required); I agree invalid "true" prints (invalid); Phone invalid "false" / required false prints nothing) and test_required_and_invalid_come_before_focused pass. The trimmed test still fails on a mutant that drops required/invalid from STATES and on one that counts invalid "false" as set | pass | `rvf1-coder/mutation.txt` |
| tests-untouched diff since tests commit 4f572f5c at HEAD 619fbfaa: no merge commits; stealth-check/t_abx.py unchanged; changed lines in two commits. 4283f3c7 (CONTRACT.md:50) is ruled accepted in DECISIONS.md by r2-verifier. 619fbfaa (RV2) removes 2 lines and changes 3 in test_snapshot.py (5 removed, 3 added): the docstring sentence "A spelling mark is not a refusal.", the Notes node with invalid "spelling", and Notes from the root's children and the expected lines. No assertion on Name, I agree or Phone changes. The coder does not rule it; the verifier of this fix wave rules it in DECISIONS.md | pass | `rvf1-coder/tests-diff.txt` |
| integration t_abx.py and the issue's integration proof (check 176) | not-exercised | the fix wave changes no code: fixwave-diff.txt shows abx/abx and stealth-check unchanged from 3c9508cb to 619fbfaa, and unchanged from b79b86ae (where r2-verifier/integration-run3.txt has 176 PASS, 0 FAIL, check 176 PASS) to 3c9508cb. This kickoff names no integration lane for this coder, and t_abx.py uses fixed ports, so it was not started. |
| main-vs-branch regression run | not-exercised | the fix wave changes no code (fixwave-diff.txt), so the r2-verifier main-vs-branch run on the same abx/abx and stealth-check (r2-verifier/main-vs-branch.txt) still applies. The next verifier owns the regression run. |

### rvf1-verifier — verifier (re-check after review fix wave rvf1) round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier (re-check after review fix wave rvf1)", "failed_checks": [], "not_exercised": ["integration t_abx.py", "focus checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV1 fixed: SKILL.md:136-137 says an unticked box shows none, or only `invalid` if it is required; :141-142 says `(invalid)` shows before any submit too, so it is no sign a click did anything. The live pre-click snapshot at HEAD acfbd773 shows `- checkbox "I agree" (invalid)` and `- textbox "Email" = "abc" (required, invalid)` before the click (repro-branch.txt lines 9-20) | pass | `rvf1-verifier/findings-check.txt` |
| RV2 fixed: test_snapshot.py:587-599 no longer has the Notes node or the spelling sentence; the kept case still fails on two mutants of the state filter (required/invalid dropped from STATES; invalid "false" counted as set). Mutant 3 (any token but "false" counts) passes; only the removed node caught it, and Chrome 158 sends every non-false aria-invalid as "true". Ruled accepted in DECISIONS.md | pass | `rvf1-verifier/mutation.txt` |
| RV3 fixed: REPORT.md prose says r2 ruled CONTRACT.md:50 accepted and has an r2-verifier table; PR #292 body line 9 says the same. The only remaining `awaits` text was the rf1-coder table row (that round's own recorded verdict) and the rvf1 test lines awaiting this round, which this round rules and updates | pass | `rvf1-verifier/findings-check.txt` |
| unit suite at HEAD acfbd773: 691 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched diff since tests commit 4f572f5c at HEAD acfbd773: no merge commits; t_abx.py unchanged; changed lines only in 4283f3c7 (CONTRACT.md:50, ruled by r2-verifier) and 619fbfaa (RV2, ruled accepted by this verifier in DECISIONS.md, '### #274 rvf1 verifier ruling on the RV2 test change') | pass | `rvf1-verifier/tests-untouched.txt` |
| main-vs-branch regression run (main ce6ca774 vs HEAD acfbd773, throwaway Chromes on 9451/9452, local pages required.html, hunt.html, spelling.html): 141 lines each, 33 differ only by the words required/invalid, main prints no state the branch lacks | pass | `rvf1-verifier/main-vs-branch.txt` |
| issue proof, live: after the click on Book prints ok with the same url, the branch snapshot shows Name (required, focused), Email = "abc" (required, invalid), Phone unmarked, I agree (invalid); unit proof test_required_and_invalid_fields_are_marked passes in the unit suite | pass | `rvf1-verifier/main-vs-branch.txt` |
| integration t_abx.py | not-exercised | the fix wave changes no browser behaviour: abx/abx and stealth-check are byte-identical to b79b86ae, where r2-verifier/integration-run3.txt has 176 PASS, 0 FAIL, exit 0, and origin/main has not moved (code-unchanged.txt). Not re-run to keep port 9335 free for other lanes. |
| focus checks | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow); no integration run this round. The diff touches no launch or focus code. |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py and the issue's integration proof (check 176)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at HEAD 174f6809 (origin/main ce6ca774 is the merge base, so no merge needed): 691 passed, exit 0 | pass | `r2-review/unit.txt` |
| issue proof (unit): test_required_and_invalid_fields_are_marked (required true -> (required), invalid "true" -> (invalid), invalid "false" + required false -> nothing), order before focused, and the captured-fixture tests pass at HEAD | pass | `r2-review/proof-unit.txt` |
| tests-untouched since tests commit 4f572f5c (additions only: 26+23+20 lines): no merge commits; the only removed/changed test lines are 4283f3c7 (CONTRACT.md:50) and 619fbfaa (test_snapshot.py, RV2), both ruled accepted in DECISIONS.md:2235 and :2247 | pass | `r2-review/tests-untouched.txt` |
| integration t_abx.py and the issue's integration proof (check 176) | not-exercised | Not re-run by the reviewer: no code under abx/abx or stealth-check changed since r2-verifier's passing run at b79b86ae (code-since-last-integration.txt: only DECISIONS.md, SKILL.md and test_snapshot.py). The raw run ../r2-verifier/integration-run3.txt:114 shows check 176 PASS with Name (required, focused), Email = "abc" (required, invalid), I agree (invalid), Phone unmarked, and Refused: name email agree; :517 176 PASS, 0 FAIL. |

### r1-gatekeeper

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict.json (all pass or pass-with-fixes; last verifier and reviewer pass) | pass | `r1-gatekeeper/gates.txt` |
| spot check of cited raw files | pass | `r1-gatekeeper/spot-check.txt` |
| tests-untouched: no unruled test change | pass | `r1-gatekeeper/tests-untouched.txt` |
| full unit suite after git merge origin/main, macOS: 691 passed | pass | `r1-gatekeeper/rebased-tests.txt` |
