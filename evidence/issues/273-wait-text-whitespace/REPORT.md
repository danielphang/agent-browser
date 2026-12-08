# #273: `wait --text` finds text copied from `snapshot` across no-break spaces, line breaks and table cells

Closes #273 (once merged). Rounds: coder r1, verifier r1 (fail: V1), coder fix wave rf1, verifier r2 (pass), review r1
(pass-with-fixes: RV1), coder review fix wave rvf1, verifier rvf1 (pass), review r2 (fail: RV2-1), gatekeeper.

## Status: left open, PR back to draft (blocking RV2-1)

The last reviewer verdict (`r2-review/verdict.json`) has one open `blocking` finding, so merge rule (1) does not hold
and the PR is turned back to draft. The loop cap is not reached; the next loop runs one fresh-coder round on RV2-1.

- **RV2-1 (blocking, Severity a+b).** The `.trim()` added for RV1 drops a space the agent typed at the edge of the
  wanted string. On a page whose text is `Price: $45 · 14 spots … Total: $450`, `wait --text ' 4 spots'` and
  `wait --text 'Total: $45 '` time out on main (correct, neither is on the page) and exit 0 at the head
  (`r2-review/trim-repro.txt`). On spaces.html's page `$4 ` and ` 45` match a page that only has `$45`
  (`r2-review/edge-test.txt`). The gatekeeper opened both files and they say this (`gatekeeper/spot-check.txt`).
- **Suggested fix (prototyped by the reviewer, `r2-review/proto-pad.txt`).** Pad the page text with a space at each end
  instead of trimming the wanted string: `(' ' + TEXT_JS + ' ').replace(/\s+/g, ' ').includes(<json>.replace(/\s+/g, ' '))`.
  test_wait_text.py and test_frames.py stay green (53 passed), the RV1 line-break cases still match, and the two
  false successes time out again. Add `$4 `/` 45` time out and `Book now ` matches as a new test function (added lines
  only). Update the DECISIONS.md #273 "Edges accepted" sentence, SKILL.md if its wording changes, and the PR body's
  Blast Radius line ("never the other way" is false while RV2-1 is open).

## What changed

- `abx/abx/cli.py` `cmd_wait`: the match collapses whitespace runs on both sides with one JS rule, in the isolated
  world: `(TEXT_JS).replace(/\s+/g, ' ').includes(<json>.replace(/\s+/g, ' ').trim())`. The page and each listed
  frame use the same expression, so frames get the fix too. `abx text` output is unchanged.
- Round 1 collapsed the wanted string in Python (`' '.join(text.split())`). Python and JS disagree on U+FEFF and
  U+001C to U+001F, so three waits that pass on main timed out (verifier r1, V1). The fix wave dropped the Python
  collapse.
- `skills/browser/SKILL.md` (the `wait` line), `DESIGN-abx.md`, `README.md` ("Development": the unit suite needs
  `node`), `DECISIONS.md` (#273 entry).
- Tests. `67ce3d98` adds lines only: `abx/tests/test_wait_text.py` drives `cmd_wait` through a fake Chrome that runs
  each expression abx sends in node, on spaces.html's real innerText. `stealth-check/www/spaces.html` and one
  t_abx.py check (`ALL_CHECKS[176]`) cover the same strings in real Chrome. `4914be1e` adds two cases, U+FEFF and
  U+001F on edges.html's innerText. `2a11bfc2` changes one line of `test_frames.py`'s fake Chrome (ruled accepted).
  `4543af71` (review fix wave) adds two cases, a line break before or after the wanted string (review RV1).
- No new CDP method, no new tell: the expression still runs through `Runtime.evaluate` in the abx isolated world.

## Proof

- Main-vs-branch regression run at `319efa6a` (`rf1-coder/compare.txt`; raw `repro-main.txt`, `repro-before.txt`,
  `repro-fix.txt`). The verifier's script waits on 33 strings on spaces.html and edges.html, in one throwaway Chrome
  per side. 0 waits do worse than main, 11 do better, 22 are the same. That set has no edge-space string, which is
  why it missed RV2-1.
- Issue proof, same files. `snapshot` prints `heading "Tee times Monday"`, `StaticText "Price: $45 · 4 spots"` and
  `button "Book now"`. `wait --text` on each, and on `7:05 AM $45`, exits 1 after 3.3 s on main and 0 in 0.12 s at
  the head. `Price: $46` times out on both.
- No string main finds is lost: a substring of the raw text stays a substring once both are collapsed with the same
  rule. The reverse does not hold at the edges (RV2-1).
- Unit: the new cases are red at the tests commits and green at the head (`rf1-coder/red.txt`). The two line-break
  cases fail with the wanted string's `.trim()` removed (`rvf1-verifier/mutation-no-trim.txt`). Full suite: 705
  passed at the reviewed head c3da07c4 (`r2-review/unit.txt`).
- Integration at `319efa6a`, run 2: `SUMMARY: 176 PASS, 0 FAIL, 5 not exercised; exit 0`. The #273 check passes with
  waits of 0.12 to 0.13 s (`rf1-coder/integration-run2.txt`, line 130). Run 1 failed only the #34 popup-during-wait
  check, the open flake #149. abx/abx, skills and stealth-check are byte-identical between 319efa6a and the head
  (`rvf1-verifier/code-unchanged.txt`), so that run covers the head's code, `.trim()` included.
- Gatekeeper: every verdict gated (`gatekeeper/gates.txt`); no unruled test change (`gatekeeper/tests-untouched.txt`:
  the one changed line, test_frames.py:93 in 2a11bfc2, is ruled accepted in DECISIONS.md by the r2 verifier).

## Decisions made without you

- Unit tests may run page JS in node. Reason: the bug is about what JS's `\s` matches, and a Python model of it
  would only test itself. The unit suite now needs `node` on PATH. GitHub's ubuntu-latest image has it; locally it
  comes from fnm. Recorded in DECISIONS.md.
- Accepted edges, recorded in DECISIONS.md: text now matches across a line or cell boundary; a string copied from
  `snapshot` across U+0085 or U+001C to U+001F still misses, as on main (nit C1). The "leading and trailing
  whitespace is dropped" edge is what RV2-1 rejects.
- `test_frames.py`'s fake Chrome regex lost its end anchor (`2a11bfc2`), ruled accepted.
- Gatekeeper: PR turned back to draft for RV2-1 rather than merged with a follow-up, because a blocking finding is
  never deferred.

## Unproven / not-exercised

- Focus checks of the integration runs: screen locked (`rf1-coder/screen-state.txt`). The diff touches no launch or
  focus code.
- No merge with origin/main was run (merge rule fails at (1)); the branch is 0 behind origin/main at the gatekeeper.

## Deferred

None. Nit RV2 (the test swaps a module global the fake reads) from review r1 stays open for the next round.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks of the integration run (frontmost restored, no focus steal)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch head d9be25a5: 701 passed, exit 0 | pass | `r1-coder/unit.txt` |
| issue proof (unit): tests/test_wait_text.py is red on the tests commit 67ce3d98 with main's code (6 failed: the 5 snapshot strings and `Book  \n now` time out; 6 passed: raw-copied strings and the 3 not-on-page strings), 12 passed on the branch (unit.txt) | pass | `r1-coder/red.txt` |
| issue proof (real Chrome): on spaces.html, `wait --text` on each string copied from `snapshot` (`Tee times Monday`, `Price: $45 · 4 spots`, `Price: $45`, `Book now`) and the two cells joined (`7:05 AM $45`) exits 0 in 0.12 s; strings copied from `text` (U+00A0, tab) still exit 0; `Price: $46` still times out (exit 1) | pass | `r1-coder/repro-branch.txt` |
| main-vs-branch regression run: the same script and page on main's code (ce6ca774): the 5 snapshot strings each time out after 3 s, exit 1; the text-copied strings exit 0 and `Price: $46` times out on both. No case does better on main (branch run: repro-branch.txt) | pass | `r1-coder/repro-main.txt` |
| integration run t_abx.py on the branch (code equal to d9be25a5 apart from the cmd_wait docstring wording, tightened after the run): SUMMARY 176 PASS, 0 FAIL, 5 not exercised, exit 0; the new #273 check PASS with waits of 0.12-0.13 s (line 130) | pass | `r1-coder/integration.txt` |
| tests-untouched: git diff 67ce3d98 d9be25a5 -- abx/tests stealth-check/t_abx.py is empty; the tests commit adds lines only (57 + 15 + 11, 0 removed) | pass | `r1-coder/tests-untouched.txt` |
| focus checks of the integration run (frontmost restored, no focus steal) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks of the integration run (launch frontmost restore, no focus steal, 3 new-tab restores)"], "blocking": 1, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch head b01f96ad, run by the verifier: 701 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on branch head b01f96ad: SUMMARY 176 PASS, 0 FAIL, 5 not exercised, exit 0; the #273 check PASS, four waits exit 0 in 0.12 s each | pass | `r1-verifier/integration.txt` |
| focus checks of the integration run (launch frontmost restore, no focus steal, 3 new-tab restores) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lines 4, 188, 193-195 are the 5 NOT-EXERCISED lines. The diff touches no launch or focus code. |
| tests-untouched: the tests commit 67ce3d98 adds lines only (57+15+11, 0 removed); git log -p --first-parent --no-merges 67ce3d98..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits; nothing to rule in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| issue proof (Done-when), real throwaway Chrome on local spaces.html: every name `snapshot` printed (`Tee times Monday`, `Price: $45 · 4 spots`, `Book now`) plus `Price: $45` and the two cells `7:05 AM $45` exit 0 in 0.13-0.14 s on the branch; the same commands exit 1 after 3.3 s on main; `Price: $46` times out on both | pass | `r1-verifier/compare.txt` |
| issue proof (unit): branch's test_wait_text.py on main's code ce6ca774 is red, 6 failed (the 5 snapshot strings and `Book  \n now`), 6 passed; 12 passed on the branch (in unit.txt) | pass | `r1-verifier/red-on-main.txt` |
| main-vs-branch regression run on the issue's reproduction (spaces.html, 14 waits, same script and Chrome build): 5 better on the branch, 9 the same, 0 better on main | pass | `r1-verifier/compare.txt` |

Findings:
- **V1** (blocking) The two sides are collapsed by different engines: the page text by JS `\s`, the wanted string by Python `str.split()`. Where they disagree, a string that main finds now times out. On a local page, in real Chrome, three waits exit 0 on main and exit 1 after 3.3 s on the branch: `Gift\ufeffcard` copied from `snapshot` (the AX name keeps U+FEFF, Python does not split on it, JS collapses it on the page side), the same string copied from `abx text`, and `Unit\x1fsep` copied from `abx text` (Python splits on U+001F, JS does not touch it on the page). U+FEFF (zero-width no-break space / stray BOM) does occur on real pages; the agent then waits the full 15 s and reports the text never appeared, the bug #273 set out to remove. — compare.txt rows `edges.html snapshot 'Gift\ufeffcard'`, `edges.html text 'Gift\ufeffcard'`, `edges.html text 'Unit\x1fsep'` (raw runs: repro-main.txt, repro-branch.txt; page: edges.html)
- **V2** (should-fix) The PR body says wait 'may now succeed where it used to time out, and never the other way'. DECISIONS.md says text copied from `abx text` 'must still match'. Both are false at b01f96ad (V1's three rows). Coder nit C1 describes only the direction where the branch fails to improve (snapshot copy of a U+0085/U+001C-1F page), not the direction where it regresses. If V1's fix lands the 'never the other way' claim becomes true for these cases; otherwise the text must say so. — compare.txt (3 rows `MAIN BETTER (regression)`); gh pr view 291 body

### rf1-coder — coder (fix wave after verify r1) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave after verify r1)", "failed_checks": [], "not_exercised": ["focus checks of both integration runs (launch frontmost restore, no focus steal, 3 new-tab restores)", "ruling of the one changed test line, abx/tests/test_frames.py:93 in 2a11bfc2 (FakeChrome regex loses its end anchor `\\)\\s*$`)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch head 319efa6a: 703 passed (701 + the 2 new cases), exit 0 | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at 319efa6a, run 2: SUMMARY 176 PASS, 0 FAIL, 5 not exercised, exit 0; the #273 check PASS (line 130). Run 1 at the same head (integration-run1.txt) had 175 PASS, 1 FAIL: the #34 popup-during-wait check (line 140), the open flake #149 (the popup never opened; same symptom on main in evidence/issues/188-upload-in-t-abx/r1-verifier/integration-main.txt); this diff does not touch that path | pass | `rf1-coder/integration-run2.txt` |
| focus checks of both integration runs (launch frontmost restore, no focus steal, 3 new-tab restores) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before each run; integration-run2.txt lines 4, 188, 193-195 are the 5 NOT-EXERCISED lines. The diff touches no launch or focus code. |
| V1 fixed in real Chrome, main-vs-branch regression run (same verifier repro.py, spaces.html + edges.html, 33 waits): main ce6ca774 vs branch before this wave vs 319efa6a: 0 waits worse than main, 0 worse than before, 11 better than main; the three V1 rows (Gift\ufeffcard from snapshot and text, Unit\x1fsep from text) exit 1 before and exit 0 at 319efa6a, as on main | pass | `rf1-coder/compare.txt` |
| issue proof (Done-when) at 319efa6a in real Chrome: the names snapshot prints on spaces.html (Tee times Monday, Price: $45 · 4 spots, Book now) and 7:05 AM $45 exit 0 in 0.12 s; main times out on each (exit 1, 3.3 s) | pass | `rf1-coder/compare.txt` |
| red then green: the 2 new test_wait_text.py cases fail at the tests commit 4914be1e (wanted string still collapsed in Python), pass on main's code, and pass at 319efa6a (14 passed) | pass | `rf1-coder/red.txt` |
| tests diff since the tests commit 67ce3d98 (git log -p --first-parent --no-merges; no merge commits): 4914be1e adds lines only (11 added, 0 removed) | pass | `rf1-coder/tests-untouched.txt` |
| ruling of the one changed test line, abx/tests/test_frames.py:93 in 2a11bfc2 (FakeChrome regex loses its end anchor `\)\s*$`) | not-exercised | the coder may not rule a test change (SKILL.md: ruled by that round's verifier, never the coder); the r2 verifier rules it in DECISIONS.md. Diff, the run showing the change alone changes no result, and the run showing the fix fails the old fake: test-change.txt |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks of both integration runs (launch frontmost restore, no focus steal, 3 new-tab restores)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch head 4a2c9dbf, run by the verifier: 703 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at 4a2c9dbf, run 2: SUMMARY 176 PASS, 0 FAIL, 5 not exercised, exit 0; the #273 check PASS (line 130). Run 1 at the same head (integration-run1.txt) had 175 PASS, 1 FAIL: the #164 V1 late-focus type check (line 36), whose key list starts with the previous command's keyup ('u','e','latefield'), the open flake #209; this diff touches only the wait expression | pass | `r2-verifier/integration-run2.txt` |
| focus checks of both integration runs (launch frontmost restore, no focus steal, 3 new-tab restores) | not-exercised | screen locked: screen-state-integration-run2.txt shows com.apple.loginwindow; integration-run2.txt lines 4, 188, 193-195 are the 5 NOT-EXERCISED lines. The diff touches no launch or focus code. |
| tests-untouched since the tests commit 67ce3d98 (no merge commits): 4914be1e adds lines only; one changed line, abx/tests/test_frames.py:93 in 2a11bfc2 (fake's regex end anchor dropped), ruled accepted by this verifier in DECISIONS.md; old regex on the head fails 6 frame tests, new regex on main's code passes all 37, head passes 37 (ruling evidence: test-change.txt) | pass | `r2-verifier/tests-untouched.txt` |
| issue proof (Done-when), real throwaway Chrome on local spaces.html at 4a2c9dbf: the names snapshot prints (`Tee times Monday`, `Price: $45 · 4 spots`, `Book now`) and `7:05 AM $45` / `Price: $45` exit 0 in 0.12 s; main ce6ca774 exits 1 on each after 3.3 s (timeout 3); SKILL.md has the any-run-of-whitespace sentence; unit cases in test_wait_text.py; t_abx.py #273 check PASS | pass | `r2-verifier/compare.txt` |
| main-vs-branch regression run, same script (r1-verifier repro.py + literal.html + padded cases), fresh Chrome per side, 48 waits: 15 better on the branch, 33 the same, 0 better on main; the three V1 rows (`Gift\ufeffcard` from snapshot and text, `Unit\x1fsep` from text) exit 0 as on main; exit codes on the 33 rows shared with rf1-coder's independent run match on both sides (raw: repro-main.txt, repro-head.txt; cross-check-rf1.txt) | pass | `r2-verifier/compare.txt` |
| V1 red-then-green: the 2 added U+FEFF/U+001F cases fail at the tests commit 4914be1e (round-1 Python collapse) and pass at the head (last block; head green in unit.txt) | pass | `r2-verifier/test-change.txt` |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at head 35d66c43 (code equal to 319efa6a plus DECISIONS.md), run by the reviewer: 703 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched since the tests commit 67ce3d98 (no merge commits): the only removed test line is test_frames.py:93's regex (2a11bfc2), ruled accepted by the r2 verifier in DECISIONS.md:2250; every other test change adds lines only | pass | `r1-review/tests-untouched.txt` |

Findings:
- **RV1** (should-fix) Dropping the wanted string's leading and trailing whitespace is a decided, user-visible behaviour (DECISIONS.md #273 entry; the verifier's hand-padded rows), but no committed test catches its removal. With `.trim()` deleted from cmd_wait, all 14 test_wait_text.py cases still pass. A string copied with a leading or trailing line break at a page edge then times out again: on spaces.html's text, `"\nTee times Monday"` and `"7:05 AM $45\n"` match with the trim and miss without it. — mutation-no-trim.txt (cli.py:525 without .trim(): 14 passed); trim-cases.txt (node: head(trim)=true no-trim=false for both strings)

### rvf1-coder — coder (review fix wave 1) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (review fix wave 1)", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at ac025ae3 plus the new test function: 705 passed (703 + the 2 new cases), exit 0 | pass | `rvf1-coder/unit.txt` |
| RV1 red then green: with .trim() removed from cli.py:525 (diff shown: that one line only), the 2 new cases fail with exit 1 timeouts and the other 14 pass; with the trim, all 16 pass (in unit.txt) | pass | `rvf1-coder/red-no-trim.txt` |
| tests diff of this wave: abx/tests/test_wait_text.py 5 added, 0 removed; no other test file touched, so no ruling is needed | pass | `rvf1-coder/tests-diff.txt` |
| integration t_abx.py | not-exercised | this wave changes only abx/tests/test_wait_text.py; abx/abx, stealth-check and skills are byte-identical to 319efa6a (code-unchanged.txt), the head whose integration run 2 passed 176/0 (rf1-coder/integration-run2.txt) |

### rvf1-verifier — verifier (re-check after review fix wave 1) round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier (re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV1 fixed: with .trim() removed from cli.py:525 (in a git-archive export of head 6dfa6ff0, the worktree untouched; diff shows that one line only), the 2 new cases test_wait_finds_text_copied_with_a_line_break_at_the_page_edge[\nTee times Monday] and [7:05 AM $45\n] fail on exit 1 (timeout) vs expected 0, the other 14 pass; at the head all 16 pass | pass | `rvf1-verifier/mutation-no-trim.txt` |
| unit suite at head 6dfa6ff0, run by the verifier: 705 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched: the fix wave (ac025ae3..6dfa6ff0) adds 5 lines to test_wait_text.py and removes 0; since the tests commit 67ce3d98 (no merge commits on the branch) the only removed test line is test_frames.py:93 in 2a11bfc2, ruled accepted in DECISIONS.md:2250 | pass | `rvf1-verifier/tests-untouched.txt` |
| integration t_abx.py | not-exercised | browser behaviour did not change: abx/abx, skills and stealth-check are byte-identical to 319efa6a (code-unchanged.txt: empty diff stat), the head whose integration run 2 passed 176 PASS / 0 FAIL (r2-verifier/integration-run2.txt); the task asks for integration only if browser behaviour changed |

### r2-review — correctness-reviewer round 2

gate: `{"gate": "fail", "stage": "07-review", "round": 2, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at head c3da07c4, run by the reviewer: 705 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched since the tests commit 67ce3d98 (no merge commits): the only removed test line is test_frames.py:93 in 2a11bfc2, ruled accepted in DECISIONS.md:2250; 4914be1e and 4543af71 add lines only | pass | `r2-review/tests-untouched.txt` |

Findings:
- **RV2-1** (blocking) Severity (a)+(b): trimming the wanted string throws away a space the agent typed at its edge, so `wait --text` reports the text appeared when only a longer word is on the page. A space at an edge is how an agent asks for a word boundary. On a page whose text is `Price: $45 · 14 spots ... Total: $450`, `wait --text ' 4 spots'` and `wait --text 'Total: $45 '` time out on main (correct, neither is on the page) and exit 0 at the head. The PR body's 'may now succeed where it used to time out' covers these false successes, and SKILL.md's 'any run of whitespace matches one space' is false at the edges, where a run matches nothing. Reproduced through the real cmd_wait of each side with the PR's own node-backed fake Chrome (the expression abx sends runs in node), not in real Chrome. — trim-repro.txt (main ce6ca774: ' 4 spots' exit 1, 'Total: $45 ' exit 1; head c3da07c4: both exit 0); edge-test.txt (on spaces.html's PAGE, head exits 0 for '$4 ' and ' 45' though the page has '$45')
