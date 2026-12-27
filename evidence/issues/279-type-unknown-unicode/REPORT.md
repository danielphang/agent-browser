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
  r1-verifier ran the same check with the same values (`r1-verifier/integration-branch.txt` line 20). The loop 6
  verifier (r4-verifier) ran it again at e4a54f31 and got the same PASS line and summary
  (`r4-verifier/integration-branch.txt`, line 21 of the full file in the raw folder).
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
- No regression after the merge: the loop 6 verifier ran the full `t_abx.py` on main c47404ed and on the branch at
  e4a54f31, on the same lane and ports, and found no check that passes on main and not on the branch. The only extra
  name on the branch is the #279 check's PASS (`r4-verifier/main-vs-branch.txt`). On main, the same `abx type` exits
  2 and types nothing (`r4-verifier/repro-main.txt`).

  ```
  main: ['SUMMARY: 302 PASS, 0 FAIL, 20 not exercised, 1555 INFO; exit 0', 'exit=0', 'elapsed_s=2558']
  branch: ['SUMMARY: 303 PASS, 0 FAIL, 20 not exercised, 1556 INFO; exit 0', 'exit=0', 'elapsed_s=2566']
  only on main: {}
  status differs (main -> branch): {}
  PASS on main, not all PASS on branch: []
  ```
- Test changes: the review fix wave changed one test line (`abx/tests/test_human.py`, raw invisible characters
  written as escapes, same values), ruled encoding-only in `DECISIONS.md`. Loop 6 changes two more, and the loop 6
  verifier ruled both accepted in `DECISIONS.md`: the #279 `check()` call that passes its name as text (fc72c226) and the
  merge's `ALL_CHECKS` resolution (6fc603a9). The call keeps the same name and, by `ast.dump`, the same other
  arguments (`r4-verifier/check-call-ruling.txt`). The new test file adds lines only
  (`r4-verifier/tests-untouched.txt`). In loop 6 a branch commit changes one test line, and the merge moves the #279
  entry from the conflict to the end of the list:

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

- At merge time (loop 6 gatekeeper): `origin/main` is still c47404ed, so `git merge origin/main` reports
  "Already up to date", and the full unit suite passes on macOS (`gk-loop6/rebased-tests.txt`):

  ```
  HEAD 1a7c40f8; macOS 27.2.1; Python 3.13.13
  1200 passed in 57.64s
  exit=0
  ```

  Since r4-verifier's integration and main-vs-branch runs at e4a54f31, only `DECISIONS.md` and evidence changed
  (`gk-loop6/spot-check.txt`), so those runs cover the product and test code being merged. The gatekeeper's own
  tests diff finds three removed or changed test lines, each ruled in `DECISIONS.md`
  (`gk-loop6/tests-untouched.txt`).

## Unproven or not exercised
- The focus checks (launch frontmost restore, focus steal, new-tab focus restore, the tabs journey's frontmost check)
  and the prerender check: the screen was locked for every integration run (`r1-verifier/screen-state.txt`,
  `c2-coder/screen-state.txt`, `r4-verifier/screen-state.txt`, `r4-verifier/screen-state-main.txt`,
  `com.apple.loginwindow`). The diff touches no launch or focus code.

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
  the name-keyed call and the appended entry, with the unit test above. The loop 6 verifier (r4-verifier) ruled the
  two test changes accepted in `DECISIONS.md`.
- The loop 6 reviewer's two doc findings (r1-review2): this report and the PR body still said the loop 6 test-change
  rulings and the main-vs-branch run after the merge were pending (RV2-1), and the #279 decision in `DECISIONS.md`
  pointed at t_abx check 186, which is main's challenge-title check after the merge (RV2-2). Both are fixed in loop 6's
  review fix wave (`rvf1-coder2/`): this report and the PR body give the ruling and the run, and the decision names
  the check. The two nits (RV2-3, RV2-4) are in the r1-review2 table below.
- rvf1-verifier2 re-checked RV2-1 and RV2-2 and found both fixed; the same script at the pre-fix commit reports
  both (`rvf1-verifier2/recheck-head.txt`, `rvf1-verifier2/recheck-prefix-control.txt`). The loop 6 reviewer's
  second round (r2-review2) passes with one nit, R2R-1 (these tables had no rvf1-verifier2 table). The gatekeeper
  regenerated the tables below, which closes it.

## Deferred and out of scope
- Nothing deferred.
- Out of scope, filed as #303: `abx type` refuses private-use characters such as U+F8FF (the Apple logo), and
  `skills/browser/SKILL.md` does not list that refusal or U+2028/U+2029 (`r1-coder/private-use-refused.txt`).
  Main behaves the same.
- Already on main: the drawer check reports its one name twice per run (#481); `c2-coder/integration.txt` shows it.

## Nits
Left as they are; none goes into an issue.
- r1-review R3 / r2-review R2-3: U+20C1 is written raw in test lines beside escaped emoji.
- r1-review2 RV2-3 / r4-verifier V4-N1: `abx/tests/test_it_check_sites.py` repeats the index walk of
  `test_it_check_ids.py`, and its docstring names the finding id GK5-1. Once #480 merges, one of the two can go.
- r1-review2 RV2-4: the loop 6 decision in `DECISIONS.md` spends two sentences on what the loop brief said about #374.
- r2-review2 R2R-1: closed by the regenerated tables below.

## Decisions made without you
- Cn also holds the 66 noncharacters and code points unassigned in every Unicode version. Python cannot tell them
  from characters newer than its tables, so abx now types them as asked. Rejected: a `unicodedata2` dependency, and a
  noncharacter guard (`DECISIONS.md`, #279 entry).
- The gatekeeper closed r2-review's two doc findings itself, without a fourth agent round (`DECISIONS.md`,
  "Gatekeeper closes review round 2's two doc findings itself").
- The loop 6 brief said the change that looks checks up by name (#374) had merged. It has not: its PR (#480) is
  open. The #279 check passes its name as text anyway, which works on main as it is and under that PR's convention
  (`DECISIONS.md`, "The type-unicode integration check passes its name as text").
- The prerender check is one of the 20 lines `t_abx.py` reports NOT-EXERCISED because the screen was locked, on main
  and on the branch alike (`r4-verifier/main-vs-branch.txt`). The gatekeeper counts it with the focus checks a locked
  screen forces, so it needs no follow-up issue. The diff does not touch prerender, launch or focus code.
- rvf1-verifier2 lists the integration run and main-vs-branch as not exercised, because its wave changed only
  `DECISIONS.md` and evidence. The gatekeeper counts r4-verifier's runs at e4a54f31 for the merged code, since the
  product and test files are the same (`gk-loop6/spot-check.txt`), and files no follow-up issue for them. Both are in
  `DECISIONS.md`, "Gatekeeper merges #279 with the lock-forced checks not exercised and no follow-up issue".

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

### r4-verifier — verifier (burn-down loop 6, narrowed: GK5-1 merge fix, test-change ruling, regression run) round 4

gate: `{"gate": "pass", "stage": "06-verify", "round": 4, "role": "verifier (burn-down loop 6, narrowed: GK5-1 merge fix, test-change ruling, regression run)", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore, tabs-journey frontmost) and the prerender check"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD e4a54f31 (origin/main c47404ed merged at 6fc603a9), macOS, CPython 3.13.13: 1200 passed, exit 0 | pass | `r4-verifier/unit.txt` |
| integration t_abx.py at HEAD e4a54f31, lane ports CDP 9343 / web 8781 (screen locked, load 6.28): 303 PASS, 0 FAIL, 20 not exercised (every one says 'screen locked'), exit 0, 2566 s; no 'not reported' line | pass | `r4-verifier/integration-branch.txt` |
| issue proof, end to end on local pages: t_abx.py reports the #279 check once, PASS, under its own name (value 'so tired \U0001fae9 \u20c1', keydowns ('\U0001fae9','',0) and ('\u20c1','',0), all input events trusted insertText); an ad hoc throwaway Chrome (CDP 9344, probe server 8791) on the branch: `abx type e4 'so tired \U0001fae9 \u20c1'` exits 0 with ok and the Name field holds that text | pass | `r4-verifier/repro-branch.txt` |
| tests-untouched: branch commits since tests commit 0ab79a67 plus the remerge-diff of 6fc603a9. Changed test lines: the #279 check() call passes its name as text (fc72c226) and the merge moves its ALL_CHECKS entry to the end; both ruled accepted in DECISIONS.md this round (same name, condition identical by ast.dump, check-call-ruling.txt). 5c27cbca's line was ruled in loop 4. test_it_check_sites.py adds lines only | pass | `r4-verifier/tests-untouched.txt` |
| main-vs-branch regression run: full t_abx.py on main c47404ed (302 PASS, 0 FAIL, 20 not exercised, exit 0, 2558 s) vs the branch (303 PASS, 0 FAIL, exit 0, 2566 s), same ports and lane: no check passes on main and not on the branch, no status differs, the only extra name is #279's PASS. Same issue reproduction on main: `abx type` exits 2 'cannot type: '\U0001fae9' is not a single printable character' and types nothing (repro-main.txt) | pass | `r4-verifier/main-vs-branch.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore, tabs-journey frontmost) and the prerender check | not-exercised | screen locked: screen-state.txt and screen-state-main.txt show com.apple.loginwindow; both runs mark the same 20 lines 'screen locked (frontmost=loginwindow)'. The diff touches no launch or focus code. |

Nits:
- **V4-N1** The new test's index count repeats test_it_check_ids.py's: every tree test_it_check_ids fails, the new test fails too. When the by-name PR (#480) lands, its test_it_check_ids counts names passed as text, and one of the two files can go. — new-test-red-on-naive-merge.txt (naive tree: test_it_check_ids passes, test_it_check_sites fails with the #279 name counted twice; real tree: both pass)

### r1-review2 — code-reviewer (burn-down loop 6, after r4-verifier) round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer (burn-down loop 6, after r4-verifier)", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD f233ad82 (origin/main c47404ed merged), macOS: 1200 passed, exit 0 | pass | `r1-review2/unit.txt` |
| tests-untouched: the branch's removed or changed test lines since tests commit 0ab79a67 (5c27cbca's parametrize line, fc72c226's check() call) and the merge 6fc603a9's ALL_CHECKS resolution each have a ruling in DECISIONS.md (lines 5550 and 5596); test_it_check_sites.py adds lines only | pass | `r1-review2/tests-untouched.txt` |
| issue proof, read not rerun: r4-verifier's full raw integration log reports the #279 check PASS under its own name with value 'so tired \U0001fae9 \u20c1', keydowns ('\U0001fae9','',0) and ('\u20c1','',0), all trusted insertText; repro-branch.txt shows `abx type e4` exit 0 and the field holding the text; main-vs-branch.txt shows no check better on main | pass | `r1-review2/../r4-verifier/repro-branch.txt` |

Findings:
- **RV2-1** (should-fix) REPORT.md and the PR body still say the two loop-6 test changes wait for the verifier's ruling and that main-vs-branch after the merge is left to the verifier. r4-verifier ruled both (DECISIONS.md:5596) and ran main-vs-branch (302 vs 303 PASS, nothing better on main). REPORT.md has no r4-verifier checks table, so its table does not show the post-merge regression run. A reader of the PR is told the merge gate is still open. — stale-docs.txt (grep of REPORT.md at HEAD and the PR body), ../r4-verifier/verdict.json
- **RV2-2** (should-fix) The #279 decision says Chrome inserts U+1FAE9 and U+20C1 '(t_abx check 186)'. After the merge, ALL_CHECKS[186] is main's challenge-title check (#280) and the #279 check is index 305, passed by name. A reader following the pointer lands on the wrong check. — stale-docs.txt: 'ALL_CHECKS[186] = challenge: a paced [::1] page titled ...', 'index of #279 name = [305]', 'DECISIONS.md:5541 ... (t_abx check 186)'

Nits:
- **RV2-3** The new file repeats test_it_check_ids.py's harness path and index walk (every tree the old test fails, this one fails too; V4-N1), and its docstring opens with the internal finding id 'GK5-1', which a reader can only resolve from the evidence folder. Two files now answer 'which test guards check call sites'. — abx/tests/test_it_check_ids.py:8-14 vs abx/tests/test_it_check_sites.py:8-20; ../r4-verifier/new-test-red-on-naive-merge.txt
- **RV2-4** The loop-6 decision spends two sentences on what the loop brief wrongly said about #374/#480. The decision stands on 'main still reads checks by index and #480 is open'; the brief's mistake is run history, not part of the decision. — DECISIONS.md:5584 'The loop-6 brief says the change that looks checks up by name (#374) has merged. On main at c47404ed it has not'

### rvf1-coder2 — coder (burn-down loop 6, review fix wave 1 after r1-review2) round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder (burn-down loop 6, review fix wave 1 after r1-review2)", "failed_checks": [], "not_exercised": ["integration t_abx.py", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the fix-wave tree (HEAD 563ea27d plus this wave's DECISIONS.md and REPORT.md edits), macOS, CPython 3.13.13: 1200 passed, exit 0 | pass | `rvf1-coder2/unit.txt` |
| tests-untouched: this wave changes DECISIONS.md (one sentence in the #279 decision), REPORT.md and files in this folder only; git diff HEAD -- abx stealth-check skills DESIGN-abx.md TELLS.md is empty, so no test line and no product line changed | pass | `rvf1-coder2/tests-untouched.txt` |
| integration t_abx.py | not-exercised | Left to the verifier after this wave, per the brief. This wave changes no file under abx, stealth-check or skills (tests-untouched.txt); r4-verifier ran t_abx.py at e4a54f31, the same product and test tree (../r4-verifier/integration-branch.txt: 303 PASS, 0 FAIL, exit 0). |
| main-vs-branch regression run | not-exercised | No product or test file changed since r4-verifier's main-vs-branch run at e4a54f31 (tests-untouched.txt); ../r4-verifier/main-vs-branch.txt (main c47404ed 302 PASS vs branch 303 PASS, only on main: {}) still describes this tree. |

### rvf1-verifier2 — verifier (burn-down loop 6, re-check after review fix wave 1: RV2-1, RV2-2) round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier (burn-down loop 6, re-check after review fix wave 1: RV2-1, RV2-2)", "failed_checks": [], "not_exercised": ["integration t_abx.py", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV2-1 fixed at HEAD 06cb6520: REPORT.md prose and the live PR #302 body no longer hold any of the stale sentences r1-review2 quoted (REPORT.md 78, 89-91; PR body 34-36) or any other pending-ruling wording; REPORT.md has an r4-verifier checks table with the main-vs-branch row; the five main-vs-branch lines REPORT.md quotes are verbatim in r4-verifier/main-vs-branch.txt; 'line 21 of the full file' is the #279 PASS line in the raw r4-verifier/integration-branch.txt; DECISIONS.md:5597 holds r4-verifier's 'accepted' ruling; PR body 40 lines. Control: the same script at the pre-fix commit 563ea27d with the pre-fix body reports every stale sentence (recheck-prefix-control.txt, exit 1) | pass | `rvf1-verifier2/recheck-head.txt` |
| RV2-2 fixed at HEAD 06cb6520: the #279 decision in DECISIONS.md no longer says 'check 186' and quotes the name of ALL_CHECKS[305], the only name carrying (#279), character for character; the raw r4-verifier integration run reports that name as PASS. ALL_CHECKS[186] is main's challenge-title check. The one '186' left in the #279 decisions is r4-verifier's ruling describing the rejected naive merge, which is correct. Control at 563ea27d reproduces the old pointer | pass | `rvf1-verifier2/recheck-head.txt` |
| unit suite at HEAD 06cb6520 (origin/main c47404ed merged, still main's tip), macOS, CPython 3.13.13: 1200 passed, exit 0 | pass | `rvf1-verifier2/unit.txt` |
| tests-untouched for this wave: 563ea27d..HEAD changes DECISIONS.md outside evidence/, no test line, no merge; abx, stealth-check, skills, DESIGN-abx.md and TELLS.md are unchanged since e4a54f31, the tree r4-verifier ruled and ran | pass | `rvf1-verifier2/tests-untouched.txt` |
| integration t_abx.py | not-exercised | The fix wave changed only DECISIONS.md and evidence (tests-untouched.txt), and the brief skips integration for a docs-or-evidence-only wave. r4-verifier ran it at e4a54f31, the same product and test tree: ../r4-verifier/integration-branch.txt, 303 PASS, 0 FAIL, 20 not exercised (screen locked), exit 0. |
| main-vs-branch regression run | not-exercised | No product or test file changed since r4-verifier's run at e4a54f31 and origin/main is still c47404ed (tests-untouched.txt); ../r4-verifier/main-vs-branch.txt (main 302 PASS vs branch 303 PASS, only on main: {}) still describes this tree. |

### r2-review2 — code-reviewer (burn-down loop 6, round 2, after rvf1-verifier2) round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer (burn-down loop 6, round 2, after rvf1-verifier2)", "failed_checks": [], "not_exercised": ["focus checks and the prerender check in the integration run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at HEAD f0e10d91 (origin/main c47404ed merged), macOS, CPython 3.13.13: 1200 passed, exit 0 | pass | `r2-review2/unit.txt` |
| tests-untouched since tests commit 0ab79a67: branch commits remove or change two test lines (5c27cbca's parametrize line, fc72c226's check() call) and merge 6fc603a9's remerge-diff moves the #279 ALL_CHECKS entry to the end; all three are ruled in DECISIONS.md (loop 4 rvf1 verifier, loop 6 r4 verifier); test_it_check_sites.py adds lines only | pass | `r2-review2/tests-untouched.txt` |
| issue proof (Done-when), read not rerun: unit tests give U+1FAE9 and U+20C1 the no-key keyDown/keyUp pair and tab, newline, ZWJ, U+2028 raise (unit.txt); full raw r4-verifier integration log line 21 reports the #279 check PASS with value 'so tired \U0001fae9 \u20c1', keydowns ('\U0001fae9','',0) and ('\u20c1','',0), every input trusted insertText; product and test tree unchanged since that run (git diff e4a54f31..HEAD touches only DECISIONS.md and evidence) | pass | `r2-review2/../r4-verifier/repro-branch.txt` |
| main-vs-branch regression run, read not rerun: main c47404ed 302 PASS / 0 FAIL, branch 303 PASS / 0 FAIL, only on main: {}, status differs: {}; same tree as HEAD | pass | `r2-review2/../r4-verifier/main-vs-branch.txt` |
| predicate equivalence: over all 1,114,112 code points on CPython 3.13.13 (Unicode 15.1), the new key_for_char accepts exactly what main's rule accepted plus category Cn (824,718 code points); nothing newly refused | pass | `r2-review2/predicate-equiv.txt` |
| focus checks and the prerender check in the integration run | not-exercised | screen locked: ../r4-verifier/screen-state.txt shows com.apple.loginwindow and integration-branch.txt marks each of the 20 lines 'screen locked (frontmost=loginwindow)'; the diff touches no launch or focus code |

Nits:
- **R2R-1** REPORT.md's checks tables end at rvf1-coder2; the last verifier round, rvf1-verifier2 (gate pass, the RV2-1/RV2-2 re-check), has no table, so the report does not show the verdict the merge rule reads as 'last verifier'. — report-tables.txt: 'grep -c rvf1-verifier2 REPORT.md' = 0; last '### ' heading is rvf1-coder2

### gk-loop6 — gatekeeper (burn-down loop 6) round 1

gate: `{"gate": "pass", "stage": "09-gatekeeper", "round": 1, "role": "gatekeeper (burn-down loop 6)", "failed_checks": [], "not_exercised": ["focus checks and the prerender check in the integration run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gate.py on every round verdict at HEAD 1a7c40f8: the last verifier (rvf1-verifier2) and last reviewer (r2-review2) pass with no blocking finding and no failed check; the only fail is gk-loop5, whose failed check (the merge with main) loop 6 fixed in merge 6fc603a9 | pass | `gk-loop6/gates.txt` |
| spot-check: the raw files rvf1-verifier2 and r2-review2 cite say what the verdicts claim; product and test tree unchanged since r4-verifier's runs at e4a54f31; diff touches no chrome.py, cli.py, test_allowlist.py or TELLS.md | pass | `gk-loop6/spot-check.txt` |
| tests-untouched: three removed or changed test lines since tests commit 0ab79a67 (5c27cbca, fc72c226, merge 6fc603a9's ALL_CHECKS resolution), each ruled accepted in DECISIONS.md; no unruled test change | pass | `gk-loop6/tests-untouched.txt` |
| full unit suite after git merge origin/main (c47404ed, already up to date), macOS: 1200 passed, exit 0 | pass | `gk-loop6/rebased-tests.txt` |
| focus checks and the prerender check in the integration run | not-exercised | screen locked: ../r4-verifier/screen-state.txt is com.apple.loginwindow and the 20 not-exercised lines in the raw integration-branch.txt each say 'screen locked'; the diff touches no launch or focus code |

