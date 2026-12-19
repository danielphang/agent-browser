# #273: `wait --text` finds text copied from `snapshot` across no-break spaces, line breaks and table cells

Closes #273. Rounds: coder r1, verifier r1 (fail: V1), coder fix wave rf1, verifier r2 (pass), review r1
(pass-with-fixes: RV1), coder review fix wave rvf1, verifier rvf1 (pass), review r2 (fail: RV2-1), gatekeeper (loop 4,
left open), coder c2 (loop 5: merge of origin/main, RV2-1 fix), verifier r4 (pass), review r3 (pass-with-fixes:
RV3-1), coder review fix wave rvf3 (RV3-1), verifier rvf3 (pass), review `review2` (pass, two nits), gatekeeper
(loop 5, `gatekeeper-l5/`).

## Status: merge rule holds

- The last verifier (rvf3) and the last reviewer (`review2`) have no blocking finding and no failed check
  (`gatekeeper-l5/gates.txt`). The reviewer read the head `01058f38`; since then only evidence changed
  (`gatekeeper-l5/spot-check.txt`).
- Every removed or changed test line since the tests commit `67ce3d98` has a ruling in DECISIONS.md, and the loop-5
  merge of origin/main resolved no test conflict (`gatekeeper-l5/tests-untouched.txt`).
- After merging origin/main `b99fa780` (merge `135bfa6e`, no conflicts), the full unit suite passes on macOS:
  894 passed (`rebased-tests.txt`). The #273 check is still `ALL_CHECKS[230]`.

| check | result | evidence file |
|---|---|---|
| gate.py over all 14 verdicts: last verifier rvf3 and last reviewer `review2` gate pass | pass | `gatekeeper-l5/gates.txt` |
| spot check: raw files cited by the last verifier and reviewer say what the verdicts claim | pass | `gatekeeper-l5/spot-check.txt` |
| tests-untouched: branch commits since `67ce3d98` plus the remerge diff of each merge, every changed line ruled | pass | `gatekeeper-l5/tests-untouched.txt` |
| full unit suite after `git merge origin/main` (`135bfa6e`): 894 passed, exit 0 | pass | `rebased-tests.txt` |

## What changed

- `abx/abx/cli.py` `cmd_wait`: both sides collapse whitespace runs with one JS rule, in the isolated world:
  `(' ' + TEXT_JS + ' ').replace(/\s+/g, ' ').includes(<json>.replace(/\s+/g, ' '))`. The page and each listed frame
  use the same expression, so frames get the fix too. `abx text` output is unchanged.
- Round 1 collapsed the wanted string in Python (`' '.join(text.split())`). Python and JS disagree on U+FEFF and
  U+001C to U+001F, so three waits that pass on main timed out (verifier r1, V1). The fix wave dropped the Python
  collapse.
- Review r1 (RV1) asked for a string copied with a line break at the page's start or end to match; the wanted string
  was then trimmed. Review r2 (RV2-1) found that the trim also dropped a space the agent typed. Coder c2 replaced the
  trim with the space added at each end of the page text, as the reviewer's prototype did (`r2-review/proto-pad.txt`).
- Two merges of origin/main. The first (`eca30258`, main at `4b17a7a6`) had conflicts in `cli.py` (main's #235
  docstring sentence kept), `SKILL.md` (both sentences kept), `DECISIONS.md` (both entry runs kept) and `t_abx.py`.
  Main's checks use `ALL_CHECKS[176]` to `[229]`, so the #273 name moved to the end of the list as `[230]` (ruled
  accepted). The second (`135bfa6e`, main at `b99fa780`) merged cleanly.
- `skills/browser/SKILL.md` (the `wait` line), `DESIGN-abx.md`, `README.md` ("Development": the unit suite needs
  `node`), `DECISIONS.md` (#273 entry, with an RV2-1 bullet).
- Tests. `67ce3d98` adds lines only: `abx/tests/test_wait_text.py` drives `cmd_wait` through a fake Chrome that runs
  each expression abx sends in node, on spaces.html's real innerText. `stealth-check/www/spaces.html` and one
  t_abx.py check cover the same strings in real Chrome. `4914be1e` adds two cases, U+FEFF and U+001F on edges.html's
  innerText. `2a11bfc2` changes one line of `test_frames.py`'s fake Chrome (ruled accepted). `4543af71` adds two
  cases, a line break before or after the wanted string (RV1). `b04b7bb4` adds four cases: `$4 ` and ` 45` time out
  on a page with `$45`, and `Book now ` and ` Price: $45 ` match (RV2-1). `d8783c10` changes 3 lines of
  `test_slow_page.py`'s fake so it finds wait's string after the merge (ruled accepted).
- No new CDP method, no new tell: the expression still runs through `Runtime.evaluate` in the abx isolated world.

## Proof

- Main-vs-branch regression run at `fbb7c19e`, the code that merges (`r4-verifier/compare.txt`; raw
  `repro-main.txt`, `repro-head.txt`). The verifier waited on 73 strings on spaces.html, edges.html (with its
  iframe), literal.html and spots.html, one throwaway Chrome per side. 0 waits do worse than main, 21 do better, 52
  are the same. All 12 negative cases time out at the head, as on main.
- Issue proof, same files. `snapshot` prints `heading "Tee times Monday"`, `StaticText "Price: $45 · 4 spots"` and
  `button "Book now"`. `wait --text` on each, and on `7:05 AM $45`, exits 1 after about 3.2 s on main and 0 in
  0.12 s at the head. `Price: $46` times out on both.
- The edge-space fix in real Chrome (`c2-coder/compare.txt`): the 6 edge-negative rows (`$4 `, ` 45`, ` 4 spots`,
  `Total: $45 `) exit 1 on main, 0 with the trim and 1 at the head.
- Unit: the RV2-1 cases are red with the trim and green at the head (`c2-coder/red.txt`). Full suite: 894 passed
  after the loop-5 merge of origin/main (`rebased-tests.txt`).
- Integration at `fbb7c19e` (`r4-verifier/integration-flake.txt`): the #273 check passes in all 4 runs. The first run
  had 1 FAIL (#164 V1 type check), which passed 3 of 3 repeats, a flake (commented on #340). Repeats 1 and 2:
  `228 PASS, 0 FAIL`. Repeat 3, at load 9.36, had 2 other FAILs already on #340.

## Decisions made without you

- Unit tests may run page JS in node. Reason: the bug is about what JS's `\s` matches, and a Python model of it
  would only test itself. The unit suite now needs `node` on PATH. GitHub's ubuntu-latest image has it; locally it
  comes from fnm. Recorded in DECISIONS.md.
- Accepted edges, recorded in DECISIONS.md: text now matches across a line or cell boundary; a string copied from
  `snapshot` across U+0085 or U+001C to U+001F still misses, as on main (nit C1).
- A space at an edge of the wanted string matches whitespace on the page or the page's start or end (RV2-1 fix).
- `test_frames.py`'s fake Chrome regex lost its end anchor (`2a11bfc2`), ruled accepted by the verifier (r2).
  `test_slow_page.py`'s fake (`d8783c10`) and the `ALL_CHECKS[230]` renumbering (`eca30258`) are ruled accepted by
  the verifier (r4).
- The gatekeeper merged with four nits open, before the loop cap, and filed them as one follow-up issue (#385). The
  merge rule lets nits stay open.

## Unproven / not-exercised

- Focus checks of the integration runs: the screen was locked (`c2-coder/screen-state.txt`,
  `r4-verifier/screen-state-integration.txt`), so 9 checks are NOT-EXERCISED in each run. The diff touches no launch
  or focus code.
- Integration was not rerun after the loop-5 merge of origin/main (`135bfa6e`). That merge brings main's fix for the
  test Chrome's pid (#271): the `chrome_main_pid` pattern in `t_abx.py`, a test in `abx/tests/test_it_focus.py` and
  evidence files. It does not touch `cmd_wait`.

## Deferred

- A wanted string of only whitespace matches at once on any page (R4-1, V3): filed as an issue (#384).
- Review nits, filed together as a follow-up issue (#385): the `cmd_wait` docstring does not say why the page text is
  padded (RV4-1), `test_wait_text.py` holds a raw U+00A0 (RV3-2), the node fake reads a module global (RV2), and two
  fakes parse wait's expression (C2-1).
- The PR body's overstatement of which edge rows time out (RV4-2) is fixed in the body. An open issue tracks the
  `ALL_CHECKS` index collision on merges (#374).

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

### c2-coder — coder (fresh, burn-down loop 5 carry-over: RV2-1 fix wave) round 4

gate: `{"gate": "pass", "stage": "06-code", "round": 4, "role": "coder (fresh, burn-down loop 5 carry-over: RV2-1 fix wave)", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch restore, prerender #233, tabs #350, no focus steal, 5 new-tab restores)", "tests-untouched since the tests commit 67ce3d98: b04b7bb4 adds 10 lines only; two changes need a verifier ruling: d8783c10 changes 3 lines of main's #235 fake in test_slow_page.py, and the merge eca30258 moves the #273 name to the end of ALL_CHECKS and changes check_wait_spaces' ALL_CHECKS[176] to [230]"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at cda09b30 (origin/main 4b17a7a6 merged in eca30258): 893 passed, exit 0 | pass | `c2-coder/unit.txt` |
| integration t_abx.py at cda09b30, lane ports CDP 9335 / web 8771: SUMMARY 228 PASS, 0 FAIL, 9 not exercised, exit 0; the #273 check (now ALL_CHECKS[230]) PASS at line 155 | pass | `c2-coder/integration.txt` |
| focus and frontmost checks of the integration run (launch restore, prerender #233, tabs #350, no focus steal, 5 new-tab restores) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lines 5, 190, 194, 243, 250-254 are the 9 NOT-EXERCISED lines, each 'screen locked (frontmost=loginwindow)'. The diff touches no launch or focus code. |
| RV2-1 red then green: test_wait_keeps_a_space_typed_at_the_edge_so_a_longer_word_does_not_match['$4 ', ' 45'] fail with the trimming code (exit 0 where 1 is expected), the other 18 pass; at cda09b30 all 20 pass (unit.txt) | pass | `c2-coder/red.txt` |
| issue proof and main-vs-branch regression run in real Chrome (throwaway Chrome on 9340, local pages on 8780; spaces.html, edges.html, literal.html, spots.html; 67 waits): head cda09b30 vs main 4b17a7a6: 0 worse, 19 better, 48 the same. The 6 RV2-1 rows (' 4 spots', 'Total: $45 ', '$4 ', ' 45' on spots.html; '$4 ', ' 45' on spaces.html) exit 1 on main, 0 before this fix (b04b7bb4, false success) and 1 at the head. The snapshot names on spaces.html exit 0 in 0.12 s at the head and 1 after 3.2 s on main | pass | `c2-coder/compare.txt` |
| tests-untouched since the tests commit 67ce3d98: b04b7bb4 adds 10 lines only; two changes need a verifier ruling: d8783c10 changes 3 lines of main's #235 fake in test_slow_page.py, and the merge eca30258 moves the #273 name to the end of ALL_CHECKS and changes check_wait_spaces' ALL_CHECKS[176] to [230] | not-exercised | the coder may not rule a test change (SKILL.md: that round's verifier rules it in DECISIONS.md). Diffs: tests-untouched.txt. For test_slow_page.py, the old fake fails the wait test at the merge head and the new fake passes all 9 tests on main's code and at the merge head: test-change-slow-page.txt. For t_abx.py, main's checks 176-229 use those indices, so the #273 name had to move: integration.txt reports every check under its own name, 0 FAIL |

### r4-verifier — verifier (narrowed: RV2-1 fix wave c2, its diff incl. the merge of origin/main, regression run) round 4

gate: `{"gate": "pass", "stage": "06-verify", "round": 4, "role": "verifier (narrowed: RV2-1 fix wave c2, its diff incl. the merge of origin/main, regression run)", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration runs (launch restore, prerender #233, tabs #350, no focus steal, 5 new-tab restores)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD fbb7c19e (origin/main 4b17a7a6 is the merge base, branch up to date), run by the verifier: 893 passed, exit 0 | pass | `r4-verifier/unit.txt` |
| integration t_abx.py at HEAD, lane A (CDP 9335, web 8771): first run 227 PASS, 1 FAIL (#164 V1 type check: a stray keyup of the previous check's last key on 'latefield'); the diff changes only wait's JS expression and does not explain it; the same command 3 more times: that check PASS 3 of 3 (0 of 3 failing = flake, commented on #340). Repeats 1 and 2: 228 PASS, 0 FAIL. Repeat 3 (load 9.36): 2 other FAILs, #164 RV1 (same stray-keyup shape) and #287 grid90 V287-3 (1 of 3 loads off-screen), both already on #340 with earlier 0-of-3 repeats, not repeated again here. The #273 check PASS in all 4 runs | pass | `r4-verifier/integration-flake.txt` |
| focus and frontmost checks of the integration runs (launch restore, prerender #233, tabs #350, no focus steal, 5 new-tab restores) | not-exercised | screen locked: screen-state-integration.txt and screen-state-repeat1..3.txt show com.apple.loginwindow; 9 NOT-EXERCISED lines per run (integration.txt lines 4, 189, 193, 242, 249-253). The diff touches no launch or focus code. |
| tests-untouched since tests commit 67ce3d98 (branch commits plus the remerge diff of merge eca30258): b04b7bb4 adds lines only; d8783c10 (3 changed lines of main's #235 fake in test_slow_page.py) and the eca30258 conflict resolution in t_abx.py (#273 name moved to the end, ALL_CHECKS[176] -> [230]) are ruled accepted in DECISIONS.md by this verifier; 2a11bfc2 was ruled in r2. Ruling evidence: old fake fails the wait test at the head, new fake passes 9/9 on main's code, new fake fails when the wanted string is absent (ruling-mutations.txt A/B/C); index 230 is the #273 name, 176 main's #274 name (t_abx-index-ruling.txt) | pass | `r4-verifier/tests-untouched.txt` |
| issue proof in real Chrome (throwaway Chrome on 9341, local pages on 8781): the names snapshot prints on spaces.html ('Tee times Monday', 'Price: $45 · 4 spots', 'Book now') exit 0 in 0.12 s at the head and 1 after about 3.2 s on main; the #273 t_abx check PASS | pass | `r4-verifier/compare.txt` |
| main-vs-branch regression run, same repro.py on both sides (73 waits on spaces.html, edges.html incl. its iframe, literal.html, spots.html): 0 worse than main, 21 better, 52 the same; all 12 negative cases (incl. RV2-1's ' 4 spots', 'Total: $45 ', '$4 ', ' 45' and the new frame cases 'Seat 12 ', ' eat 12A') time out at the head as on main. RV2-1 re-check: with .trim() put back the two new RV2-1 tests fail, without the pad the two RV1 edge tests fail (ruling-mutations.txt D, F) | pass | `r4-verifier/compare.txt` |

### r3-review — correctness-reviewer (burn-down loop 5, review round 1 of this loop; folder r3-review because r1-review and r2-review exist from loop 4) round 3

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 3, "role": "correctness-reviewer (burn-down loop 5, review round 1 of this loop; folder r3-review because r1-review and r2-review exist from loop 4)", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at head 9d7be764 (code equal to fbb7c19e, which r4-verifier tested), run by the reviewer: 893 passed, exit 0 | pass | `r3-review/unit.txt` |
| tests-untouched since the tests commit 67ce3d98: branch commits (git log -p --first-parent --no-merges) plus the remerge diff of eca30258. Added lines only in b04b7bb4, 4543af71, 4914be1e; the changed lines in 2a11bfc2 (test_frames.py), d8783c10 (test_slow_page.py) and the eca30258 resolution (ALL_CHECKS[176] -> [230]) are each ruled accepted in DECISIONS.md (lines 2257, 2266, 2276) | pass | `r3-review/tests-untouched.txt` |

Findings:
- **RV3-1** (should-fix) REPORT.md and the PR body still say the two test changes from loop 5 (d8783c10 in test_slow_page.py, the ALL_CHECKS[230] move in merge eca30258) wait for a verifier ruling, and REPORT.md's status line says it is waiting for the re-verify. The r4 verifier ruled both accepted in DECISIONS.md:2266 and :2276, and REPORT.md has no r4-verifier section in its checks table. A gatekeeper or user reading REPORT.md or the PR would count those test changes as unruled, which the Severity rule makes blocking (e). — stale-status.txt

### rvf3-coder — coder (review fix wave after review r3, burn-down loop 5; folder rvf3-coder because rvf1-coder holds loop 4's round-3 coder evidence) round 5

gate: `{"gate": "pass", "stage": "06-code", "round": 5, "role": "coder (review fix wave after review r3, burn-down loop 5; folder rvf3-coder because rvf1-coder holds loop 4's round-3 coder evidence)", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 1bfca192 plus this wave's evidence edits (code byte-identical to fbb7c19e): 893 passed, exit 0 | pass | `rvf3-coder/unit.txt` |
| tests-untouched for this wave: git diff HEAD -- abx/tests stealth-check/t_abx.py is empty, and nothing outside evidence/ changed; abx, stealth-check and skills are byte-identical to fbb7c19e | pass | `rvf3-coder/code-unchanged.txt` |
| RV3-1 fix: REPORT.md above its Checks tables and the PR body no longer call the d8783c10 and eca30258 test changes unruled; both now say ruled accepted, the status line names the r4 rulings, and the regenerated tables hold r4-verifier, r3-review and rvf3-coder sections. The stale phrases left in the file are inside the c2-coder table row and the r3-review finding, both quoted from their verdicts | pass | `rvf3-coder/stale-check.txt` |
| integration t_abx.py | not-exercised | this wave changes only REPORT.md and the PR body; abx, stealth-check and skills are byte-identical to fbb7c19e (code-unchanged.txt), the head where the r4 verifier ran t_abx.py four times with the #273 check PASS in each (r4-verifier/integration-flake.txt) |

### rvf3-verifier — verifier (re-check after review fix wave rvf3, burn-down loop 5; folder rvf3-verifier because rvf1-verifier holds loop 4's round-3 verifier evidence) round 5

gate: `{"gate": "pass", "stage": "06-code", "round": 5, "role": "verifier (re-check after review fix wave rvf3, burn-down loop 5; folder rvf3-verifier because rvf1-verifier holds loop 4's round-3 verifier evidence)", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV3-1 fixed in REPORT.md: the status line reads 'the edge-space fix is verified and every changed test line is ruled'; the prose above ## Checks calls d8783c10 and the eca30258 ALL_CHECKS[230] move ruled accepted by the verifier (r4), matching DECISIONS.md:2266 and :2276; no pending phrase is left in the prose. The only remaining matches are the c2-coder table row and the RV3-1 finding, both printed by report.py from earlier verdicts. The tables hold r4-verifier, r3-review and rvf3-coder sections | pass | `rvf3-verifier/stale-check.txt` |
| REPORT.md tables equal a fresh report.py run over the same 12 verdicts (diff ignoring blank lines is empty) | pass | `rvf3-verifier/report-regen.txt` |
| RV3-1 fixed in PR 291: body line 11 says d8783c10 and the ALL_CHECKS[230] renumbering are ruled accepted; no 'wait for' or 'pending' ruling text; 35 lines, the six headings in order, links REPORT.md; the live body equals rvf3-coder/pr-body-after.md apart from a trailing newline; PR is open and ready (not draft) at head e4c80db4 | pass | `rvf3-verifier/pr-body-check.txt` |
| tests-untouched and code-unchanged for the fix wave: nothing outside evidence/ changed since 9d7be764; abx, stealth-check and skills are byte-identical to fbb7c19e, the head the r4 verifier tested | pass | `rvf3-verifier/code-unchanged.txt` |
| regression: full unit suite at e4c80db4, 893 passed, exit 0 (same count as c2-coder and r4-verifier) | pass | `rvf3-verifier/unit.txt` |
| integration t_abx.py | not-exercised | the fix wave changed no browser behaviour: abx, stealth-check and skills are byte-identical to fbb7c19e (code-unchanged.txt), where the r4 verifier ran t_abx.py four times with the #273 check PASS (r4-verifier/integration-flake.txt) |

### review2 — code-reviewer round 4

gate: `{"gate": "pass", "stage": "07-review", "round": 4, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 01058f38 (cd abx && uv run pytest -q): 893 passed, exit 0 | pass | `review2/unit.txt` |
| tests-untouched since tests commit 67ce3d98 (branch commits plus remerge diff of eca30258): every removed or changed line is ruled in DECISIONS.md (test_frames.py:93 by r2-verifier; test_slow_page.py 3 lines in d8783c10 and the ALL_CHECKS[176]->[230] move in eca30258 by r4-verifier) | pass | `review2/tests-untouched.txt` |
| integration t_abx.py | not-exercised | Reviewer round; no code or test line changed since fbb7c19e, where r4-verifier ran it (only DECISIONS.md and evidence differ, git diff --stat fbb7c19e HEAD -- . ':!evidence'). Its raw run is ../r4-verifier/integration.txt. |
