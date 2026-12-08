# #279 `abx type` types emoji and symbols newer than Python's Unicode tables

## What changed
- `abx/abx/human.py` `key_for_char` refuses a character by Unicode category: Cc, Cf, Cs, Co, Zl, Zp (control,
  format, surrogate, private use, line and paragraph separators). It used `str.isprintable()`, which calls every
  code point the running Python does not know (category Cn) unprintable. So CPython 3.13 (Unicode 15.1) refused
  U+1FAE9 🫩 and the riyal sign U+20C1, and 3.11 (Unicode 14.0) also refused 2022 emoji such as U+1FA77
  (`r1-coder/repro-main.txt`, `r1-coder/categories.txt`). Cn now types as a character with no US key
  (`code ""`, keyCode 0), the path 😀 already takes. No new CDP method, no new event shape, no new tell.
- `DESIGN-abx.md` (type) lists what is refused; `DECISIONS.md` records the rule, its tradeoff, the one test-change
  ruling and the gatekeeper's doc fixes. `skills/browser/SKILL.md` already promises single emoji, which now holds.
- Tests: commit 0ab79a67 (added lines only) adds 4 Cn cases, the CLI parse of `"so tired 🫩"`, the refusal of U+2028,
  U+2029, a lone surrogate and U+E000, and `stealth-check/t_abx.py` check 186. Review fix wave 1 (5c27cbca) adds
  `test_noncharacter_claims_no_key_on_every_python` (U+FFFF, U+10FFFF), which stays Cn on every Python, so the guard
  against a revert does not age out as Python's tables catch up (`rvf1-verifier/r1-mutant-check.txt`).

## Proof it works
- Done-when, integration: `r1-verifier/integration-branch.txt` line 20. `abx type e4 'so tired 🫩 ⃁' --clear` exits 0
  with `ok`, the Name field holds `so tired \U0001fae9 ⃁`, the two new characters are keydowns with `code ""`
  and keyCode 0, and all 12 input events are trusted `insertText`. Full run: 186 PASS, 0 FAIL, 5 not exercised
  (focus only). The coder's run says the same (`r1-coder/integration.txt` line 20).
- Done-when, unit: the new cases fail on main's predicate (`r1-coder/red.txt`) and pass on the branch. The mutation
  run reverts only the predicate and fails all 7 #279 cases on CPython 3.11 and 3.13, and the noncharacter cases on
  3.14 too (`rvf1-verifier/r1-mutant-check.txt`).
- No regression: `r1-verifier/main-vs-branch.txt` finds no check that passes on main and not on the branch.
  Chrome inserts noncharacters and never-assigned code points exactly as typed, and U+2028 and ZWJ are still refused
  (`r1-verifier/hunt-branch.txt`). Over all 1,114,112 code points on CPython 3.11, 3.13 and 3.14, only Cn changes,
  from refuse to accept (`r1-coder/predicate-diff.txt`, `r1-coder/other-pythons.txt`).
- Merge gate: `git merge origin/main` was already up to date (origin/main a36d9e70 is the merge-base); full unit
  suite 710 passed on macOS (`rebased-tests.txt`). Every verdict gates pass or pass-with-fixes (`gates.txt`).
- Test changes: one test line changed after the tests commit (`abx/tests/test_human.py:291`, raw invisible characters
  written as escapes, same values). rvf1-verifier ruled it encoding-only in `DECISIONS.md`. All other test lines are
  additions and `t_abx.py` is unchanged since the tests commit (`gk/tests-untouched.txt`).

## Unproven or not exercised
- The 3 focus checks (launch frontmost restore, focus steal, new-tab focus restore): the screen was locked for every
  integration run (`r1-verifier/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or focus code.
- Integration was not rerun after the review fix wave: that wave changed only `abx/tests/test_human.py`
  (`rvf1-verifier/product-unchanged.txt`, `r2-review/product-unchanged.txt`), so r1-verifier's runs describe the
  final product code.

## Review findings and how they closed
- r1-review R1 (tests stop catching a revert on newer Pythons) and R2 (raw invisible characters in a test line): fixed
  in 5c27cbca, re-checked by rvf1-verifier.
- r2-review R2-1 (the test-change ruling quoted the raw characters it says were replaced) and R2-2 (this report and
  the PR body were stale): both are docs and evidence, fixed by the gatekeeper in its own commit. The ruling now
  shows ASCII escapes and `DECISIONS.md` holds no raw Zl, Zp or Co code point (`gk/decisions-ascii-check.txt`). This
  report and the PR body are rewritten from every verdict. The R2-1 and R2-2 lines in the r2-review table below are
  the reviewer's record and are closed.
- r1-review R3 / r2-review R2-3 (raw U+20C1 in `test_human.py:282` and `t_abx.py:1556/1563`, nit): left as is.
  Escaping it would be a changed test line needing a ruling, for a glyph-rendering nit.

## Deferred and out of scope
- Nothing deferred: the loop closed under its cap.
- Out of scope, filed as #303: `abx type` refuses private-use characters such as U+F8FF (the Apple logo), and
  `skills/browser/SKILL.md` does not list that refusal or U+2028/U+2029 (`r1-coder/private-use-refused.txt`).
  Main behaves the same.

## Decisions made without you
- Cn also holds the 66 noncharacters and code points unassigned in every Unicode version. Python cannot tell them
  from characters newer than its tables, so abx now types them as asked instead of refusing. Rejected: a
  `unicodedata2` dependency, and a noncharacter guard (`DECISIONS.md`, #279 entry).
- The gatekeeper closed r2-review's two doc findings itself instead of a fourth agent round (`DECISIONS.md`,
  "Gatekeeper closes review round 2's two doc findings itself").

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)", "main-vs-branch regression run (full t_abx.py on main)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 0ab79a67 with main's human.py; the 4 Cn cases (U+1FAE9, U+1FADF, U+1FAEA, U+20C1) raise ValueError 'not a single printable character' and the CLI parse of "so tired 🫩" exits 2; 5 failed, 703 passed | pass | `r1-coder/red.txt` |
| unit suite on the branch at fde494e8 (708 passed) | pass | `r1-coder/unit.txt` |
| issue proof (unit): U+1FAE9, U+1FADF, U+1FAEA and U+20C1 give the no-key keyDown(text)/keyUp pair (code "", keyCode 0); U+2028, U+2029, a lone surrogate and U+E000 still raise, as tab, newline, NUL and ZWJ do in the unchanged test_unprintable_chars_raise; `abx type e30 "so tired 🫩"` parses | pass | `r1-coder/unit.txt` |
| issue proof (integration, t_abx.py check 186): `abx type e4 'so tired 🫩 ⃁' --clear` exits 0 with `ok`; index.html's Name field holds 'so tired \U0001fae9 \u20c1'; keydowns for U+1FAE9 and U+20C1 carry code '' and keyCode 0; all 12 input events are trusted insertText (integration.txt line 20; integration/transcript.txt lines 72-78 and the later snapshot at line 243) | pass | `r1-coder/integration.txt` |
| integration t_abx.py at fde494e8 (lane A, screen locked): 186 PASS, 0 FAIL, 5 not exercised (focus only), exit 0; every probe-wide tell check passes | pass | `r1-coder/integration.txt` |
| tests-untouched: git diff 0ab79a67 -- abx/tests stealth-check/t_abx.py is empty at fde494e8; the tests commit adds lines only (22 + 16, 0 removed); no merge commits | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch regression run (full t_abx.py on main) | not-exercised | left to the verifier. The coder ran the full integration on the branch only; repro-main.txt shows main refusing the same text at argument parsing (exit 2). |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch head 7773835e: 708 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at branch head 7773835e (screen locked): 186 PASS, 0 FAIL, 5 not exercised (focus only), exit 0; check 186 (#279) passes and every probe-wide tell check passes | pass | `r1-verifier/integration-branch.txt` |
| tests-untouched: no merge commits; tests commit 0ab79a67 adds 22 + 16 lines and removes none; git log -p --first-parent --no-merges 0ab79a67..HEAD -- abx/tests stealth-check/t_abx.py is empty | pass | `r1-verifier/tests-untouched.txt` |
| issue proof, end to end on local pages (throwaway Chrome 9335): `abx type <Name field> "so tired 🫩" --clear` exits 0 with ok and the field holds exactly 'so tired 🫩'; '…🫩 ⃁', U+1FADF, U+1FAEA also land exactly, as do 'so tired 🫩 ⃁' in fields.html's textarea; the new characters' keydowns carry code '' and keyCode 0 and every input event is trusted insertText; U+2028 and ZWJ still exit 2 with nothing typed. Unit half: U+1FAE9/U+20C1 no-key pair and tab/newline/ZWJ/U+2028 raising pass in unit.txt | pass | `r1-verifier/hunt-branch.txt` |
| main-vs-branch regression: full t_abx.py on main a36d9e70 (185 PASS, 0 FAIL, 5 not exercised) vs branch (186 PASS, 0 FAIL): no check passes on main and not on the branch, the only difference is the new #279 check; same hunt reproduction on main refuses every Cn case with exit 2 'not a single printable character' and types nothing, branch types each exactly | pass | `r1-verifier/main-vs-branch.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before every run; integration-branch.txt and integration-main.txt list the focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch head 819ca857: 708 passed | pass | `r1-review/unit.txt` |

Findings:
- **R1** (should-fix) The regression tests pin the fix only while their characters are Cn on the Python that runs them, and requires-python is >=3.11 with no pinned interpreter. With key_for_char reverted to main's isprintable() predicate, CPython 3.13 fails all 5 new cases but CPython 3.14 (Unicode 16) passes test_cli_accepts_emoji_newer_than_python and the U+1FAE9 and U+1FADF cases: only 2 of 5 still catch the bug, and on a Python with Unicode 17 tables none would. A revert of the fix would then ship green. This is the verifier's V1 nit, reproduced as a mutation run and raised to should-fix because the guard is the only thing that stops a revert. — r1-review/mutant-drift.txt (3.13: 5 failed; 3.14: 2 failed, 3 passed, including the CLI test); r1-coder/other-pythons.txt
- **R2** (should-fix) The refusal test's cases U+2028, U+2029 and U+E000 are written as raw invisible characters, not escapes. `gh pr diff 302` prints the line as `@pytest.mark.parametrize("ch", [" ", " ", "\ud83d", ""])`, which reads as two plain spaces and an empty string: a reader concludes the test asserts that spaces raise (contradicting test_unicode_spaces_claim_no_key six lines up) and duplicates the "" case of test_unprintable_chars_raise. The same line escapes \ud83d, and the file's precedent escapes every invisible character (line 233 \u200d, line 272 \u3000 \u00a0 \u202f). Tools that split on str.splitlines() also see U+2028/U+2029 as line breaks and misnumber the file. — r1-review/raw-invisible-chars.txt (test_human.py:291: U+2028 Zl, U+2029 Zp, U+E000 Co raw; cat -v of the line; precedent lines 233 and 272)

### rvf1-coder — coder (review fix wave 1) round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder (review fix wave 1)", "failed_checks": [], "not_exercised": ["integration t_abx.py", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at the fix-wave tree (committed unchanged as 5c27cbca): 710 passed (708 + the 2 new noncharacter cases), CPython 3.13.13 | pass | `rvf1-coder/unit.txt` |
| R1 fix proof: with key_for_char put back to main's isprintable() predicate in a scratch copy, test_noncharacter_claims_no_key_on_every_python fails both cases (U+FFFF, U+10FFFF: Cn on every Python) on CPython 3.11 (Unicode 14.0), 3.13 (15.1) and 3.14 (16.0), including 3.14 where 3 of the 5 older #279 cases pass the mutant; the unmutated branch passes all 7 #279 cases on all three | pass | `rvf1-coder/mutant-every-python.txt` |
| R2 encoding-only: test_separators_surrogates_and_private_use_raise's parametrize values are identical before and after (U+2028 Zl, U+2029 Zp, U+D83D Cs, U+E000 Co, by ast.literal_eval); the line now holds no raw non-ASCII code point | pass | `rvf1-coder/r2-encoding-only.txt` |
| tests-untouched diff 0ab79a67..HEAD (no merge commits): test_human.py +9 -1; 8 added lines (the R1 test) and one changed line, test_human.py:291 (R2, escapes only), which awaits this round's verifier ruling in DECISIONS.md; t_abx.py untouched | pass | `rvf1-coder/tests-untouched.txt` |
| integration t_abx.py | not-exercised | This wave changes only abx/tests/test_human.py; abx/abx, abx/pyproject.toml, stealth-check and skills are byte-identical to 7773835e (product-unchanged.txt), where r1-verifier ran the full integration (r1-verifier/integration-branch.txt: 186 PASS, 0 FAIL). Not rerun, to keep the fixed ports free for lane A. |
| main-vs-branch regression run | not-exercised | No product change in this wave (product-unchanged.txt); r1-verifier/main-vs-branch.txt at 7773835e still describes this head's product code. |

### rvf1-verifier — verifier (re-check after review fix wave 1) round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier (re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["integration t_abx.py", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 7ab6784d: 710 passed, exit 0 (CPython 3.13 via uv) | pass | `rvf1-verifier/unit.txt` |
| R1 fixed: own mutation run (git archive of HEAD, key_for_char predicate set back to main a36d9e70:131). test_noncharacter_claims_no_key_on_every_python fails both cases (U+FFFF, U+10FFFF) under the mutant on CPython 3.11 (Unicode 14.0), 3.13 (15.1) and 3.14 (16.0); on 3.14 the older cases U+1FAE9, U+1FADF and the CLI test pass the mutant (now So), the new cases still fail it. Unmutated branch: 7/7 pass on all three | pass | `rvf1-verifier/r1-mutant-check.txt` |
| R2 fixed: test_human.py:291 is ASCII-only at HEAD and renders as escapes in gh pr diff 302; ast.literal_eval of its list gives identical values before (52acff61) and after (U+2028 Zl, U+2029 Zp, U+D83D Cs, U+E000 Co) | pass | `rvf1-verifier/r2-encoding-check.txt` |
| tests-untouched diff 0ab79a67..HEAD (no merge commits; origin/main a36d9e70 is still the merge-base): one changed test line (test_human.py:291, R2), ruled encoding-only in DECISIONS.md in this round; all other test-diff lines are additions; t_abx.py unchanged since tests commit | pass | `rvf1-verifier/tests-untouched.txt` |
| integration t_abx.py | not-exercised | Fix wave changed only abx/tests/test_human.py: git diff 819ca857..HEAD outside evidence/ and abx/tests is empty (product-unchanged.txt), so browser behaviour did not change. r1-verifier's run at the same product tree: ../r1-verifier/integration-branch.txt, 186 PASS 0 FAIL (screen locked, 5 not exercised). Not rerun, to keep the fixed ports free for lane A. |
| main-vs-branch regression run | not-exercised | No product file changed since r1-verifier's main-vs-branch run (product-unchanged.txt); ../r1-verifier/main-vs-branch.txt still describes this head's product code. |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py and main-vs-branch regression run"], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 840b9008: 710 passed, exit 0 (CPython 3.13 via uv) | pass | `r2-review/unit.txt` |
| tests-untouched at HEAD: 0ab79a67..HEAD has no merge commits, merge-base is origin/main a36d9e70; one changed test line (test_human.py:291, escapes only, ruled encoding-only in DECISIONS.md by rvf1-verifier), all other lines added; t_abx.py unchanged after the tests commit | pass | `r2-review/tests-untouched.txt` |
| issue proof still describes HEAD: no product, doc-for-agents or stealth-check file changed since 7773835e, where r1-verifier ran check 186 (integration-branch.txt line 20: value 'so tired \U0001fae9 \u20c1', keydowns ('',0), all trusted insertText) and hunt-branch.txt ('so tired 🫩' lands exactly, exit 0); only DECISIONS.md and test_human.py differ | pass | `r2-review/product-unchanged.txt` |
| integration t_abx.py and main-vs-branch regression run | not-exercised | Not rerun by the reviewer: product unchanged since r1-verifier's runs at 7773835e (product-unchanged.txt; ../r1-verifier/integration-branch.txt 186 PASS 0 FAIL; ../r1-verifier/main-vs-branch.txt: nothing passes on main and fails on the branch). Ports left free for lane A. |

Findings:
- **R2-1** (should-fix) The test-change ruling for R2 repeats the defect it rules on. It says test_human.py:291 'now writes U+2028, U+2029 and U+E000 as `"<raw U+2028>"`, `"<raw U+2029>"`, `"<raw U+E000>"` instead of the raw invisible characters': the three examples are the raw characters, not the escapes. gh pr diff 302 renders them as `" "`, `" "`, `""`, so the ruling a cold reader uses to judge the test change states the opposite of what the line holds. U+2028/U+2029 are also line breaks to str.splitlines(), so DECISIONS.md now numbers differently in such tools (2326 vs 2324 lines). — r2-review/raw-chars-in-changed-files.txt (DECISIONS.md:2316: U+2028 Zl col 40, U+2029 Zp col 47, U+E000 Co col 54; ascii(line) shown)
- **R2-2** (should-fix) REPORT.md is stale and, since 5c27cbca, false. Line 27 says no test line was removed or changed after the tests commit; test_human.py:291 was changed (ruled encoding-only). Lines 37-38 say the main-vs-branch run was left to the verifier and Chrome's handling of noncharacters was not run; r1-verifier ran both. The checks table has only the r1-coder section, and none of r1-verifier, r1-review, rvf1-coder, rvf1-verifier. The PR body still says 708 passed and leaves main-vs-branch to the verifier (now 710, and run). This is r1-review's R4 nit, raised because the report now states a false fact about test changes, which is what the gatekeeper's test-change rule reads. — REPORT.md lines 27, 37, 38 vs ../rvf1-verifier/tests-untouched.txt, ../r1-verifier/main-vs-branch.txt, ../r1-verifier/hunt-branch.txt; r2-review/tests-untouched.txt; r2-review/unit.txt (710 passed)
