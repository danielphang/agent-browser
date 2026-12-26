# #279 `abx type` types emoji and symbols newer than Python's Unicode tables

## What changed
- `abx/abx/human.py` `key_for_char` refuses a character by Unicode category: Cc, Cf, Cs, Co, Zl, Zp (control,
  format, surrogate, private use, line and paragraph separators). It used `str.isprintable()`, which calls every
  code point the running Python does not know (category Cn) unprintable. So CPython 3.13 (Unicode 15.1) refused
  U+1FAE9 🫩 and the riyal sign U+20C1, and 3.11 (Unicode 14.0) also refused 2022 emoji such as U+1FA77
  (`r1-coder/repro-main.txt`, `r1-coder/categories.txt`). Cn now types as a character with no US key
  (`code ""`, keyCode 0), the path 😀 already takes. No new CDP method, no new event shape, no new tell.
- `DESIGN-abx.md` (type) lists what is refused; `DECISIONS.md` records the rule, its tradeoff, the test-change
  rulings and the gatekeeper's doc fixes. `skills/browser/SKILL.md` already promises single emoji, which now holds.
- Tests: commit 0ab79a67 (added lines only) adds 4 Cn cases, the CLI parse of `"so tired 🫩"`, the refusal of U+2028,
  U+2029, a lone surrogate and U+E000, and a `stealth-check/t_abx.py` check. Review fix wave 1 (5c27cbca) adds
  `test_noncharacter_claims_no_key_on_every_python` (U+FFFF, U+10FFFF), which stays Cn on every Python, so the guard
  against a revert does not age out as Python's tables catch up (`rvf1-verifier/r1-mutant-check.txt`).
- Burn-down loop 6 merges `origin/main` at c47404ed into the branch (merge 6fc603a9). Main gives `ALL_CHECKS[186]`
  to its challenge-title check (#280), so the #279 integration check now passes its name as text (fc72c226), and its
  `ALL_CHECKS` entry follows main's last name. A new unit test, `abx/tests/test_it_check_sites.py` (61ca69ea), fails
  when one check name has two call sites, read by index or passed as text.
- The merge brings `abx press` of one character (#360), which uses the same rule: `abx press 🫩` now sends the
  keyDown(text)/keyUp pair, `code ""` and keyCode 0, that `abx press 😀` sends on main. `Meta+🫩` and U+2028 stay
  refused (`c2-coder/press-cn.txt`).

## Proof it works
- Done-when, integration: after the merge, the #279 check passes under its own name (`c2-coder/integration.txt`,
  run at 99b412c0, which differs from 61ca69ea only in the new test's docstring, `c2-coder/head-diff.txt`):

  ```
  PASS type: emoji and symbols newer than Python's Unicode tables land as trusted insertText, keydowns with no key (#279) — exit=0 line1='ok' err='' value='so tired \U0001fae9 ⃁' keys=[..., (' ', 'Space', 32), ('\U0001fae9', '', 0), (' ', 'Space', 32), ('⃁', '', 0)] input=[..., ('\U0001fae9', 'insertText', True), (' ', 'insertText', True), ('⃁', 'insertText', True)]
  SUMMARY: 303 PASS, 0 FAIL, 20 not exercised, 1556 INFO; exit 0
  exit=0 wall=2564s
  ```

  Main's challenge-title check (#280) reports its own name once, and no name is left unreported. Before the merge,
  r1-verifier ran the same check with the same values (`r1-verifier/integration-branch.txt` line 20).
- Done-when, unit: the new cases fail on main's predicate (`r1-coder/red.txt`) and pass on the branch. The mutation
  run reverts only the predicate and fails all 7 #279 cases on CPython 3.11 and 3.13, and the noncharacter cases on
  3.14 too (`rvf1-verifier/r1-mutant-check.txt`).
- Merge with main: the full unit suite passes at 61ca69ea (`c2-coder/unit.txt`: `1200 passed`). With the #279 name
  put back where the branch had it, ahead of main's names, main's `ALL_CHECKS[186]` read reports the #279 name as
  well. Main's `test_it_check_ids.py` passes that tree, and the new test fails it (`c2-coder/red-naive-merge.txt`):

  ```
  naive merge: len(ALL_CHECKS)=306 index of #279 name=186 ALL_CHECKS[186]="type: emoji and symbols newer than Python's Unicode tables land as tru"
  E       assert {'type: emoji...ey (#279)': 2} == {}
  1 failed, 1 passed in 0.13s
  ```
- No regression before the merge: `r1-verifier/main-vs-branch.txt` finds no check that passes on main a36d9e70 and
  not on the branch. Chrome inserts noncharacters and never-assigned code points exactly as typed, and U+2028 and ZWJ
  are still refused (`r1-verifier/hunt-branch.txt`). Over all 1,114,112 code points on CPython 3.11, 3.13 and 3.14,
  only Cn changes, from refuse to accept (`r1-coder/predicate-diff.txt`, `r1-coder/other-pythons.txt`).
- Test changes: the review fix wave changed one test line (`abx/tests/test_human.py`, raw invisible characters
  written as escapes, same values), ruled encoding-only in `DECISIONS.md`. Loop 6 changes two more, which wait for
  that round's verifier to rule in `DECISIONS.md`: the #279 `check()` call that passes its name as text (fc72c226)
  and the merge's `ALL_CHECKS` resolution (6fc603a9). The new test file adds lines only
  (`c2-coder/tests-untouched.txt`). In loop 6 a branch commit changes one test line, and the merge moves the #279 entry
  from the conflict to the end of the list:

  ```
  -    check(ALL_CHECKS[186], r.code == 0 and pl is not None and [k["key"] for k in ks] == list(new)
  +    check("type: emoji and symbols newer than Python's Unicode tables land as trusted insertText, keydowns with no key "
  +          "(#279)",
  +          r.code == 0 and pl is not None and [k["key"] for k in ks] == list(new)

  $ git show --remerge-diff 6fc603a9 -- abx/tests stealth-check/t_abx.py
  -<<<<<<< fc72c226 (test(stealth-check): #279's check passes its name as text)
  -    "type: emoji and symbols newer than Python's Unicode tables land as trusted insertText, keydowns with no key (#279)",
  -=======
  ...
  ->>>>>>> c47404ed (feat(abx): remove named profiles; ABX_PORT alone keeps the wrong-profile warning (#460) (#488))
  +    "type: emoji and symbols newer than Python's Unicode tables land as trusted insertText, keydowns with no key (#279)",
  ```

## Unproven or not exercised
- The focus checks (launch frontmost restore, focus steal, new-tab focus restore, the tabs journey's frontmost check)
  and the prerender check: the screen was locked for every integration run (`r1-verifier/screen-state.txt`,
  `c2-coder/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or focus code.
- Main-vs-branch after the merge: the loop 6 coder did not run it; it is left to that round's verifier.

## Review findings and how they closed
- r1-review R1 (tests stop catching a revert on newer Pythons) and R2 (raw invisible characters in a test line): fixed
  in 5c27cbca, re-checked by rvf1-verifier.
- r2-review R2-1 (the test-change ruling quoted the raw characters it says were replaced) and R2-2 (this report and
  the PR body were stale): both are docs and evidence, fixed by the gatekeeper in its own commit. The ruling now
  shows ASCII escapes and `DECISIONS.md` holds no raw Zl, Zp or Co code point (`gk/decisions-ascii-check.txt`).
  The R2-1 and R2-2 lines in the r2-review table below are the reviewer's record and are closed.
- r1-review R3 / r2-review R2-3 (raw U+20C1 in `test_human.py` and `t_abx.py`, nit): left as is.
  Escaping it would be a changed test line needing a ruling, for a glyph-rendering nit.
- The loop 5 gatekeeper's merge finding (GK5-1: main and the branch both used `ALL_CHECKS[186]`): fixed in loop 6 by
  the name-keyed call and the appended entry, with the unit test above. The two test changes wait for the verifier's
  ruling.

## Deferred and out of scope
- Nothing deferred.
- Out of scope, filed as #303: `abx type` refuses private-use characters such as U+F8FF (the Apple logo), and
  `skills/browser/SKILL.md` does not list that refusal or U+2028/U+2029 (`r1-coder/private-use-refused.txt`).
  Main behaves the same.
- Already on main: the drawer check reports its one name twice per run (#481); `c2-coder/integration.txt` shows it.

## Decisions made without you
- Cn also holds the 66 noncharacters and code points unassigned in every Unicode version. Python cannot tell them
  from characters newer than its tables, so abx now types them as asked. Rejected: a `unicodedata2` dependency, and a
  noncharacter guard (`DECISIONS.md`, #279 entry).
- The gatekeeper closed r2-review's two doc findings itself, without a fourth agent round (`DECISIONS.md`,
  "Gatekeeper closes review round 2's two doc findings itself").
- The loop 6 brief said the change that looks checks up by name (#374) had merged. It has not: its PR (#480) is
  open. The #279 check passes its name as text anyway, which works on main as it is and under that PR's convention
  (`DECISIONS.md`, "The type-unicode integration check passes its name as text").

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

Nits:
- **C1** Pre-existing, unchanged by this PR: `abx type` refuses private-use characters such as U+F8FF (the Apple logo, Option-Shift-K on a Mac US keyboard) with 'not a single printable character', and SKILL.md's list of refused characters names neither private-use characters nor U+2028/U+2029. Proposed as a new issue in this agent's output. — private-use-refused.txt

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

Nits:
- **V1** The regression test's characters are Cn only on today's Python. On CPython 3.14 (Unicode 16.0) U+1FAE9 and U+1FADF are already So, so only U+1FAEA and U+20C1 exercise the Cn path; on a Python with Unicode 17 tables none of the four would, and a revert to str.isprintable() would pass the test silently. A permanently-Cn code point (a noncharacter such as U+FFFF or U+10FFFF, which hunt-branch.txt shows Chrome inserts exactly) would keep the guard on every Python and also pin the DECISIONS.md tradeoff. — other-pythons.txt (3.14.5 unicodedata 16.0.0 ['So', 'So', 'Cn', 'Cn'])

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at branch head 819ca857: 708 passed | pass | `r1-review/unit.txt` |

Findings:
- **R1** (should-fix) The regression tests pin the fix only while their characters are Cn on the Python that runs them, and requires-python is >=3.11 with no pinned interpreter. With key_for_char reverted to main's isprintable() predicate, CPython 3.13 fails all 5 new cases but CPython 3.14 (Unicode 16) passes test_cli_accepts_emoji_newer_than_python and the U+1FAE9 and U+1FADF cases: only 2 of 5 still catch the bug, and on a Python with Unicode 17 tables none would. A revert of the fix would then ship green. This is the verifier's V1 nit, reproduced as a mutation run and raised to should-fix because the guard is the only thing that stops a revert. — r1-review/mutant-drift.txt (3.13: 5 failed; 3.14: 2 failed, 3 passed, including the CLI test); r1-coder/other-pythons.txt
- **R2** (should-fix) The refusal test's cases U+2028, U+2029 and U+E000 are written as raw invisible characters, not escapes. `gh pr diff 302` prints the line as `@pytest.mark.parametrize("ch", [" ", " ", "\ud83d", ""])`, which reads as two plain spaces and an empty string: a reader concludes the test asserts that spaces raise (contradicting test_unicode_spaces_claim_no_key six lines up) and duplicates the "" case of test_unprintable_chars_raise. The same line escapes \ud83d, and the file's precedent escapes every invisible character (line 233 \u200d, line 272 \u3000 \u00a0 \u202f). Tools that split on str.splitlines() also see U+2028/U+2029 as line breaks and misnumber the file. — r1-review/raw-invisible-chars.txt (test_human.py:291: U+2028 Zl, U+2029 Zp, U+E000 Co raw; cat -v of the line; precedent lines 233 and 272)

Nits:
- **R3** U+20C1 (Unicode 17, unknown to most fonts) is written raw while the emoji on the same lines are escaped (\U0001fae9), so the reader sees a tofu box or nothing and must trust the comment for which code point it is. — r1-review/raw-invisible-chars.txt
- **R4** Both still say the main-vs-branch integration run was left to the verifier and that Chrome's handling of noncharacters/never-assigned code points was not run. r1-verifier ran both (main-vs-branch.txt: nothing passes on main and not on the branch; hunt-branch.txt: U+FDD0, U+FFFE, U+FFFF, U+1FFFF, U+10FFFF, U+0378, U+E0080 land exactly). The checks table has no r1-verifier section. — REPORT.md lines under 'Unproven or not exercised'; r1-verifier/main-vs-branch.txt; r1-verifier/hunt-branch.txt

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

Nits:
- **R2-3** r1-review R3, still open: U+20C1 is written raw beside escaped emoji on the same lines; most fonts have no glyph for it (Unicode 17), so the reader sees a box or nothing. — r2-review/raw-chars-in-changed-files.txt

### gk-loop5 — gatekeeper (burn-down loop 5) round 1

gate: `{"gate": "fail", "stage": "09-gatekeeper", "round": 1, "role": "gatekeeper (burn-down loop 5)", "failed_checks": ["git merge origin/main (41c5f953) applies with conflicts resolved keeping both intents"], "not_exercised": ["full unit suite after git merge origin/main (rebased-tests.txt)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gate.py on every round verdict at HEAD 9d712ad0: no blocking finding, no failed check (r1-review and r2-review pass-with-fixes, all should-fix closed in loop 4 per DECISIONS.md and REPORT.md) | pass | `gk-loop5/gates.txt` |
| git merge origin/main (41c5f953) applies with conflicts resolved keeping both intents | fail | `gk-loop5/merge-conflict.txt` |
| full unit suite after git merge origin/main (rebased-tests.txt) | not-exercised | The merge was aborted (merge-conflict.txt, index-collision.txt), so there is no merged tree to test. The loop-4 run at merge-base a36d9e70 (../rebased-tests.txt, 710 passed) predates main's #280-#290 and #233 merges. |

Findings:
- **GK5-1** (should-fix) Merging origin/main conflicts in DECISIONS.md (two independent appends, trivial) and in t_abx.py's ALL_CHECKS list, which is positional. Main has 217 entries and gives index 186 to #280's challenge check; the branch gives index 186 to #279's check. Keeping both list entries without renumbering would make the #279 check report under #280's name. A correct merge appends the #279 entry (index 217 on main 41c5f953) and changes the branch's check(ALL_CHECKS[186], ...) call to that index: a changed test line in a conflict resolution, which the test-change rule says the round's verifier must rule on (never the coder), and the renumbered check should be seen to pass in a t_abx.py run. A gatekeeper may not edit code or spawn agents, so the merge is left for the next loop. — index-collision.txt, merge-conflict.txt

### c2-coder — coder (burn-down loop 6, carry-over: merge origin/main, name-keyed check) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (burn-down loop 6, carry-over: merge origin/main, name-keyed check)", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore, tabs-journey frontmost) and the prerender check", "main-vs-branch regression run (full t_abx.py on main c47404ed)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD 61ca69ea (origin/main c47404ed merged), macOS, CPython 3.13.13: 1200 passed, exit 0 | pass | `c2-coder/unit.txt` |
| integration t_abx.py at 99b412c0 on lane ports CDP 9343 / web 8781 (screen locked): 303 PASS, 0 FAIL, 20 not exercised (all lock-forced focus/frontmost/prerender lines), exit 0; HEAD 61ca69ea differs from 99b412c0 only in the new unit test's docstring (head-diff.txt) | pass | `c2-coder/integration.txt` |
| issue proof (integration), after the merge: the #279 check reports PASS once under its own name: `abx type` exits 0 with ok, the Name field holds 'so tired \U0001fae9 \u20c1', the keydowns for U+1FAE9 and U+20C1 carry code '' and keyCode 0, all 12 input events are trusted insertText; main's #280 challenge-title name is reported once by its own check, and no line says 'not reported: nothing in the run checked it' | pass | `c2-coder/integration.txt` |
| tests diff since the tests commit 0ab79a67, branch commits plus the merge's remerge-diff: the new test file adds lines only; two test changes wait for this round's verifier ruling in DECISIONS.md: the #279 check() call now passes its name as text (fc72c226), and the merge's ALL_CHECKS resolution appends the #279 name after main's last name (6fc603a9); 5c27cbca's line was ruled in loop 4 | pass | `c2-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore, tabs-journey frontmost) and the prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt marks each of the 20 lines 'screen locked (frontmost=loginwindow)'. The diff touches no launch or focus code. |
| main-vs-branch regression run (full t_abx.py on main c47404ed) | not-exercised | Left to the verifier: one integration run at a time per lane, and the branch run took 2564 s (integration.txt last line). r1-verifier/main-vs-branch.txt compared main a36d9e70 with the pre-merge branch. |
