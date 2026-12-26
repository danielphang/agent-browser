# Report: each integration check passes its own name to `check()` (#374)

Status: not merged. One should-fix finding from the second review (R2-1, a `check()` name missing from
`ALL_CHECKS` passes the name tests) goes to a fix wave; see Gatekeeper below.

## What changed

Each `check()` call in `stealth-check/t_abx.py` passes its check's name as text, spelled as in `ALL_CHECKS`. No line
reads `ALL_CHECKS` by index. `ALL_CHECKS` stays the list of expected names, and the end-of-run guard that fails a
name nothing reported (#270) still reads it. A new check appends its name to `ALL_CHECKS` and passes the same text
to `check()`.

- `r1-coder/codemod.py` rewrote the 282 calls that read a constant index. A call that fits in 120 columns kept its
  line; a longer one got the name on its own line(s) and the rest of the line below it. The script then asserted
  that every `check()` call, in order, reads the same name and passes the same other arguments as before
  (`r1-coder/codemod.txt`: `check: each of the 308 check() calls reads the same name and passes the same other
  arguments as before`).
- By hand: 11 loops and helper calls that computed an index (`ALL_CHECKS[214 + i]`, `covered(..., 92)` and the
  like) now carry their 30 names in their own tuples, and the launch-failure loop reports the names not yet reported,
  which replaces `ALL_CHECKS[1:]`. Two docstrings that named checks by index now name them by text.
- `abx/tests/test_it_check_names.py` (the tests commit, f168c5a9) fails when any line reads `ALL_CHECKS` by
  position, and when a name in `ALL_CHECKS` has no call site. A call site is the first argument of a `check()` call,
  or an element of a tuple; the loops and helper calls hand their names to `check()` in tuples.
- `abx/tests/test_it_check_ids.py` (#17) counts the same call sites and fails when a name has two. The fix wave
  (rf1) changed both tests to count call sites. Before it, the first counted `ALL_CHECKS[<constant>]` reads and
  passed on any file once none were left (finding V374-1), and the name test searched every string constant outside
  the list (finding V374-2).

No check's condition, detail, design tag or order changed, and no abx code changed.

## Proof

- Red, then green. On the tests commit both new tests failed: 297 reads of `ALL_CHECKS` by position, and 309 names
  written nowhere outside the list (`r1-coder/red.txt`). On the branch the whole unit suite passed
  (`r1-coder/unit.txt`: `1211 passed`).
- The same checks, by name. With each `ALL_CHECKS[k]` in main's file replaced by its name, main and the branch differ
  only at the hand-edited sites, the launch-failure loop and the two docstrings (`r1-coder/equivalence.txt`:
  `changed lines: -32 +33`). The 30 names the loops and helpers carry match main's indexes for those sites in order
  (`r1-coder/static-names.txt`).
- Each of the 312 names has exactly one call site: 282 as the first argument of `check()` and 30 in tuples
  (`rf1-coder/call-sites.txt`). Three names are also abx command words, so they appear as string constants outside
  the list more often than at call sites:

```
call sites per name: {1: 312}  (count -> number of names)
as check()'s first argument: 282; in a tuple: 30
names written as a string constant outside the list more often than at call sites: [('back', 23, 1), ('text', 37, 1), ('screenshot', 3, 1)]  (name, constants, call sites)
```

- The tests catch the failure. A positional read put back, a copied call that keeps another check's name, and a name
  changed in `ALL_CHECKS` alone each fail `test_it_check_names.py` (`r1-coder/mutations.txt`). After the fix wave, a
  second call site for an existing name fails `test_it_check_ids.py`, and a misspelled or copied name fails the name
  tests, for `back` and `text` too and where a loop row or helper call carries the name. Before the fix wave, the
  verifier's three edits passed (`rf1-coder/repro-before.txt`):

```
branch + a second call site for 'snapshot: display:none honeypot not listed': pytest exit 0
branch, check("back", ...) renamed check("bakc", ...) (a typo in the call): pytest exit 0
branch, check("text", ...) renamed check("back", ...) (a copied call that keeps another name): pytest exit 0
```

  After it (`rf1-coder/guard-mutations.txt`):

```
branch + a second call site for 'snapshot: display:none honeypot not listed': pytest exit 1
    FAILED abx/tests/test_it_check_ids.py::test_no_two_call_sites_report_the_same_check
branch, check("back", ...) renamed check("bakc", ...) (a typo in the call): pytest exit 1
    FAILED abx/tests/test_it_check_names.py::test_every_all_checks_name_has_a_call_site
branch, check("text", ...) renamed check("back", ...) (a copied call that keeps another name): pytest exit 1
    FAILED abx/tests/test_it_check_ids.py::test_no_two_call_sites_report_the_same_check
    FAILED abx/tests/test_it_check_names.py::test_every_all_checks_name_has_a_call_site
branch + a second covered('modal.html', ...) call (a helper call that carries three names, copied): pytest exit 1
branch, the third `refused` row carries the first row's name (a copied loop row that keeps another name): pytest exit 1
branch, a typo in a loop row's name ('cut emoji in the page text' -> 'cut emoji in the page txt'): pytest exit 1
branch, 'back' renamed in ALL_CHECKS alone (the list entry, not its call): pytest exit 1
```
- Two branches merge with no change to any `check()` call (the issue's Done-when). `r1-coder/merge_proof.py` cuts
  branches X and Y from one commit; each appends a name and adds one call. Both append at the end of `ALL_CHECKS`, so
  the merge conflicts there; keeping both lines resolves it (`git merge-file --union`). On the branch's file
  (`r1-coder/merge-proof.txt`):

```
lines of branch x that the merge removed or changed: []
lines of branch y that the merge removed or changed: []
reports per new name: [('merge proof: X', 1), ('merge proof: Y', 1)]
unit tests on the merged file (test_it_check_names.py, test_it_check_ids.py): exit 0
```

  On main's file, with main's convention (each call reads the index its name had when written):

```
merged line 4654: check(ALL_CHECKS[312], ...) reports 'merge proof: X'
merged line 4664: check(ALL_CHECKS[312], ...) reports 'merge proof: X'
reports per new name: [('merge proof: X', 2), ('merge proof: Y', 0)]
```

- The full integration run passed (`r1-coder/integration.txt`, ports 9335/8771, screen locked):
  `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`. Its 331 gating rows equal, in name, order and
  status, the rows of main's code run by the #149 rvf1 verifier at b5b6ec71, whose `stealth-check/` and `abx/abx/`
  equal main 5aee27ca. No name went unreported (`r1-coder/compare-results.txt`):

```
same names in the same order: True
rows whose status differs: []
branch: ALL_CHECKS names 312; reported once 311; never []; more than once [('snapshot: off-screen aria-modal drawer stays in the page; the open modal is listed first (#3, #40)', 2)]
```

  The drawer check reports one name for each of two `--max` caps (12000 and 4000), on main as on the branch; a
  follow-up issue is proposed for it.
- The hand-edited launch-failure loop. With an `open` shim that exits 1 first on `PATH`, abx cannot launch Chrome.
  Branch and main then print the same 312 rows once each run's own folder is masked: the launch FAIL, then 311 names
  `not run: abx did not start/launch`, every name once (`r1-coder/launch-failure.txt`).

## Open branches

Ten open issue PRs add `check(ALL_CHECKS[N], …)` lines (#355, #327, #311, #279, #180, #179, #171, #165, #104, #72).
After this merges, `test_it_check_names.py` fails on each of them until its own new calls pass names. Converting
those calls on the branch's head, where their indexes still point at the branch's own names, and then merging main
was tried on #72's branch in a scratch clone (`r1-coder/open-branch-72.txt`): `t_abx.py` conflicted only at the end
of `ALL_CHECKS`, and after keeping both sides' lines the name tests passed and all 313 names were written once.
Running `codemod.py` on a branch after it merges main would bake in that merge's stale indexes (inferred).

## Unproven or not exercised

- Focus and frontmost checks: the screen was locked (`r1-coder/screen-state.txt`: `com.apple.loginwindow`), so
  they printed NOT-EXERCISED. The diff touches no launch or focus code.
- The last integration run, the r2 verifier's at 75048f5c, also ran with the screen locked
  (`r2-verifier/screen-state.txt`), so no run exercised the focus checks on this PR's code.
- The main-vs-branch comparison uses an earlier run of main's code (the #149 rvf1 verifier's, at b5b6ec71); no run
  of main 5aee27ca was made in this round.
- The coder fix wave (rf1) ran no integration run. It changed only the two name tests, and `stealth-check/` is
  unchanged since the r1 verifier's runs (`rf1-coder/tests-diff.txt`).
- The review fix wave (rvf1) ran no integration run. It changed the PR body, `REPORT.md` and its own evidence
  folder, and no line in `abx/` or `stealth-check/` (`rvf1-coder/tests-diff.txt`).

## Decisions made without the user

- Names as text in each call; the issue also offered short keys looked up in a dict. Keys would have needed 312 new
  identifiers, and two branches picking the same next key would collide at merge (inferred; recorded in
  `DECISIONS.md`).
- `abx/tests/test_it_check_ids.py` stays. The fix wave (rf1) points it at names: it counts each `ALL_CHECKS` name's
  call sites and fails on two. The r2 verifier ruled its changed lines and the name test's accepted in
  `DECISIONS.md` (`r2-verifier/tests-diff.txt`).
- Any tuple element counts as a call site. A tuple that held `back`, `text` or `screenshot` as a command word would
  read as a second call site and fail `test_it_check_ids.py`. Today each of those names has one call site
  (`rf1-coder/call-sites.txt`).
- The gatekeeper reads the Done-when ("t_abx.py reports every name once") as the failure the issue describes: no
  name is read by two call sites or by none. Each of the 312 names has one call site, so the proof holds. The drawer
  check still reports its one name twice per run, once for each `--max` cap, as main does
  (`r2-verifier/main-vs-branch.txt`). Fixing that changes a check name, which `INTENT.md` puts out of scope, so it is
  filed as #481 (`DECISIONS.md`, "#374 Done-when").

## Verifier round 1

The r1 verifier reran everything at fa2ba808 (code as bd886d55) and ruled the `t_abx.py` changes accepted in
`DECISIONS.md` ("Ruling: the #374 changed lines").

- Main and the branch, run one after the other on ports 9335/8771 with the screen locked, print the same rows
  (`r1-verifier/main-vs-branch.txt`):

```
main: {'PASS': 308, 'NOT-EXERCISED': 23, 'INFO': 1623}
branch: {'PASS': 308, 'NOT-EXERCISED': 23, 'INFO': 1623}
gating rows equal in name, order and status: True
all rows equal in name and order once ref ids (e<n> and frame refs f<n>e<n>, which differ run to run) read e<N>: True
```

- By AST, main's file with each `ALL_CHECKS[<constant>]` replaced by its name matches the branch outside the
  hand-edited sites (`r1-verifier/ast-equiv.txt`: `identical: 184; docstring-only differences: 1; other
  differences: 7`). The 30 names at those sites match main's indexes (`r1-verifier/loop-sites.txt`: `sites: 12;
  names checked: 30; sites differing: 0`).
- A real `git merge` of two branches that each append a name and a call conflicts only on the appended
  `ALL_CHECKS` lines (`r1-verifier/merge-git.txt`): `check() call sites per new name: [('merge proof: X', 1),
  ('merge proof: Y', 1)]`; with main's convention `[('merge proof: X', 2), ('merge proof: Y', 0)]`.
- Two should-fix findings (`r1-verifier/guard-mutations.txt`). `test_it_check_ids.py` now passes on any file, so a
  second call site for an existing name passes the branch's unit suite and fails main's (V374-1). The name test
  cannot see the calls for `back`, `text` and `screenshot`, which are also abx command words (V374-2).
- Pre-existing on main: the drawer check reports its one name twice in every run.

## Coder fix wave (rf1)

The rf1 coder fixed both should-fix findings in the two name tests (What changed, Proof); `stealth-check/` did not
change. The unit suite passed (`rf1-coder/unit.txt`: `1211 passed`). The r2 verifier ruled the changed test lines
(finding C374-3, `rf1-coder/tests-diff.txt`).

## Verifier round 2

The r2 verifier checked the two r1 findings, the fix wave's diff and a regression run at 75048f5c, and ruled the
fix wave's changed test lines accepted in `DECISIONS.md` ("Ruling: the #374 fix wave's changed lines in the two name
tests").

- Both findings are fixed, and main catches the same edits (`r2-verifier/guard-mutations.txt`):

```
branch 75048f5c, V374-1: a second check() call for 'snapshot: display:none honeypot not listed': pytest exit 1 (expected fail) OK
branch 75048f5c, V374-2: check("back", ...) misspelled check("bakc", ...): pytest exit 1 (expected fail) OK
branch 75048f5c, V374-2: check("text", ...) renamed check("back", ...) (copied call keeps another name): pytest exit 1 (expected fail) OK
main 5aee27ca, V374-1 on main: a second check() call for ALL_CHECKS[4] ('snapshot: display:none honeypot not listed'): pytest exit 1 (expected fail) OK
```

- The unit suite passed (`r2-verifier/unit.txt`: `1211 passed`). The branch integration run printed
  `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0` (`r2-verifier/integration-branch.txt`, screen
  locked). Its rows match the r1 verifier's run of main 5aee27ca, which is still `origin/main`
  (`r2-verifier/main-vs-branch.txt`: `gating rows equal in name, order and status: True`).
- With the new tests, the real-git merge proof still holds (`r2-verifier/merge-git.txt`: `check() call sites per
  new name: [('merge proof: X', 1), ('merge proof: Y', 1)]`, `name tests on the merged tree: pytest exit 0`).
- Nit: a `check()` call removed while its name stays in an unrelated tuple passes both name tests. Main has no name
  test, so the same removal passes there too.

## Review round 1

The r1 reviewer read the diff at cf371bcb and found nothing blocking (`r1-review/verdict.json`). The unit suite
passed (`r1-review/unit.txt`: `1211 passed`).

- One should-fix finding (R374-1). The PR body still said the fix wave's name-test edits await the next ruling
  (blocking finding C374-3), and the r2 verifier had already ruled them accepted.
- Two nits. The launch-failure loop builds the set of reported names that `fail_unreported()` also builds (R374-2),
  and the two name tests each write out the call-site rule (R374-3).

## Coder fix wave (rvf1)

The rvf1 coder corrected the PR body's Blast Radius section. It now says verifier rulings in `DECISIONS.md` accept
both test changes (`rvf1-coder/repro-after.txt`):

```
$ grep -n "C374-3\|await the next ruling" pr-body-after.txt
exit 1 (1 = no match)
```

The ten open issue PRs that section names each still add `check(ALL_CHECKS[N], …)` lines
(`rvf1-coder/open-branches.txt`). No code or test changed, and the unit suite passed (`rvf1-coder/unit.txt`:
`1211 passed`).

## Verifier round 3 (rvf1)

The rvf1 verifier checked the review fix wave at 3e79cdae and found nothing new (`rvf1-verifier/verdict.json`).
The live PR body no longer reports the fix wave's test edits as awaiting a ruling (`rvf1-verifier/r374-1-recheck.txt`:
`grep -n "C374-3\|await the next ruling\|awaits" pr-body-live.txt` → `exit 1 (1 = no match)`). The wave changed only
files under `evidence/` (`rvf1-verifier/fix-wave-scope.txt`), and the unit suite passed (`rvf1-verifier/unit.txt`:
`1211 passed`). It ran no integration run, since nothing outside `evidence/` and `DECISIONS.md` changed after the r2
verifier's run.

## Review round 2

The r2 reviewer read the diff at e1b69ead and found nothing blocking (`r2-review/verdict.json`). The unit suite
passed (`r2-review/unit.txt`: `1211 passed`), and no line of `t_abx.py` reads `ALL_CHECKS` by subscript
(`r2-review/call-names.txt`).

- One should-fix finding (R2-1). The name tests check one direction: each `ALL_CHECKS` name needs a call site, but
  a name passed to `check()` need not be in `ALL_CHECKS`. A new gating `check()` call whose name is never added to
  the list passes both name tests, and the end-of-run guard (#270) never covers it. On main the same omission
  raises `IndexError` (`r2-review/unlisted-call.txt`):

```
3 passed in 0.18s
pytest exit=0
...
check(ALL_CHECKS[312], ...) -> IndexError: list index out of range (the run stops at that call)
```

  The suggested fix adds a test (added lines only): every constant first argument of a gating `check()` call is in
  `ALL_CHECKS`, except `focus: frontmost app restored after new-tab click`, which main already leaves out of the
  list. The PR body's Tradeoffs line "the name tests fail when the two drift apart" then holds, or it says that
  only the list-to-call direction is tested.
- One nit (R2-2): the Gates tables stopped at the rvf1 coder. The tables below now include every round.

## Gatekeeper (r2-gatekeeper)

`gate.py` on every verdict (`r2-gatekeeper/gates.txt`): the last verifier rounds pass (r2 verifier and rvf1
verifier, exit 0) and the last review passes with fixes (r2 review, exit 10). The two earlier `fail` gates are the
coder rounds' unruled test changes, C374-1 and C374-3, which the r1 and r2 verifiers ruled accepted in
`DECISIONS.md` (lines 5282 and 5325). No test line changed after 71561819, and the branch has no merge commit, so no
test change is unruled.

Spot checks. `r2-review/unlisted-call.txt` shows the unlisted call passing the name tests and main's `IndexError`,
as R2-1 claims. `rvf1-verifier/r374-1-recheck.txt` shows the grep with no match and both ruling headings, as the
rvf1 verifier claims. `r2-verifier/main-vs-branch.txt` shows `gating rows equal in name, order and status: True`
and the same drawer count for main and the branch.

**The PR is not merged yet.** R2-1 is an open should-fix and the loop cap is not reached, so under the merge rule
it goes to a fix wave. No blocking finding and no failed check is open, so the PR stays ready for review.

## Deferred

Nothing is deferred to a follow-up issue yet. R2-1 goes to the next fix wave.

The drawer check reports its one name twice per run, on main as on the branch. It is filed as #481, outside this
PR's scope (see Decisions).

## Nits

- The launch-failure loop builds the set of reported names that `fail_unreported()` also builds (R374-2).
- The two name tests each write out the call-site rule (R374-3).
- Any tuple element counts as a call site, so a `check()` call removed while its name stays in an unrelated tuple
  passes both name tests; main has no name test (V374-R2-1, C374-4).
- The coder's merge proof resolves the conflict with `git merge-file --union`; a real `git merge` gives the same
  result (V374-3).
- `test_it_check_ids.py` counted only constant-index reads before the fix wave (C374-2, fixed by rf1).
- The Gates tables omitted the rvf1 verifier round (R2-2, fixed in this report).

## Gates

### r1-coder — coder round 1

gate: `{"gate": "fail", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": ["tests-untouched: `git diff f168c5a9 -- abx/tests stealth-check/t_abx.py` leaves abx/tests unchanged and removes 371 and adds 889 lines in t_abx.py; not yet ruled in DECISIONS.md (finding C374-1)"], "not_exercised": ["focus and frontmost checks"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: on the tests commit f168c5a9 both new tests fail, with 297 positional reads of ALL_CHECKS and 309 names written nowhere outside the list | pass | `r1-coder/red.txt` |
| full unit suite at bd886d55: 1211 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py at bd886d55, ports 9335/8771, screen locked: 308 PASS, 0 FAIL, 23 not exercised (lock-forced), 1623 INFO, exit 0 | pass | `r1-coder/integration.txt` |
| main-vs-branch regression run: the branch run's 331 gating rows equal, in name, order and status, those of main's code run by the #149 rvf1 verifier at b5b6ec71 (stealth-check/ and abx/abx/ equal main 5aee27ca) | pass | `r1-coder/compare-results.txt` |
| issue proof, each name reported: in the branch run 311 of 312 ALL_CHECKS names are reported once and none never; the drawer check reports its one name twice by design (a loop over --max 12000 and 4000), as main's run does | pass | `r1-coder/compare-results.txt` |
| issue proof, merge: branches X and Y each append a name and one check() call; merged with both sides of the ALL_CHECKS conflict kept, no line of either branch changes, each new name is reported by one call, and the name tests pass. With main's convention the same merge reports X twice and Y never, and test_it_check_ids fails | pass | `r1-coder/merge-proof.txt` |
| equivalence: main's t_abx.py with each ALL_CHECKS[k] replaced by its name differs from the branch only at the 11 hand-edited sites, the launch-failure loop and two docstrings (-32 +33 unparsed lines); codemod.py asserted that all 308 check() calls read the same name with the same other arguments | pass | `r1-coder/equivalence.txt` |
| static names: each of the 312 ALL_CHECKS names is written exactly once outside the list, and the 30 names the loops and helper calls carry equal main's indexes for those sites, in order | pass | `r1-coder/static-names.txt` |
| mutations: a positional read put back, a copied call that keeps another check's name, and a name changed in ALL_CHECKS alone each fail test_it_check_names.py; the branch passes | pass | `r1-coder/mutations.txt` |
| launch-failure loop (hand-edited): with Chrome's launch blocked by an `open` shim, branch and main each print the launch FAIL and 311 `not run` rows, every ALL_CHECKS name once; the rows are equal once each run's own folder is masked | pass | `r1-coder/launch-failure.txt` |
| tests-untouched: `git diff f168c5a9 -- abx/tests stealth-check/t_abx.py` leaves abx/tests unchanged and removes 371 and adds 889 lines in t_abx.py; not yet ruled in DECISIONS.md (finding C374-1) | fail | `r1-coder/tests-diff.txt` |
| focus and frontmost checks | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow before the run); 23 NOT-EXERCISED lines in integration.txt; the diff touches no launch or focus code |

Findings:
- **C374-1** (blocking) Changed test lines awaiting the verifier's ruling (Severity e). The change is the test harness itself: 371 removed and 889 added lines in t_abx.py. The equivalence, static-name and main-vs-branch checks show each call reads the same name with the same other arguments as on main. — tests-diff.txt; equivalence.txt; static-names.txt; compare-results.txt

Nits:
- **C374-2** It counts reads of ALL_CHECKS by constant index; with none left it counts nothing and passes. A copied call that keeps another check's name now leaves a name unwritten, which test_it_check_names.py catches (mutations.txt, M2). Removing the old test is a changed test line, so the coder left it. — mutations.txt; static-names.txt

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks"], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at fa2ba808 (code as bd886d55): 1211 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on the branch, lane A ports 9335/8771, screen locked: 308 PASS, 0 FAIL, 23 not exercised (all lock-forced), 1623 INFO, exit 0 | pass | `r1-verifier/integration-branch.txt` |
| main-vs-branch regression run: main 5aee27ca run right after the branch on the same ports; 331 gating rows equal in name, order and status, all 1954 rows equal in name and order once ref ids are masked, both exit 0, neither has a FAIL or a never-reported name | pass | `r1-verifier/main-vs-branch.txt` |
| issue proof, merge with real git: branches X and Y each append a name and add one check() call 265 lines apart; `git merge` conflicts only on the two appended ALL_CHECKS lines, both kept; each branch's call is unchanged, each new name has one call site, and both name tests pass. Main's convention on the same merge: both calls read ALL_CHECKS[312] = 'merge proof: X', Y has none | pass | `r1-verifier/merge-git.txt` |
| issue proof, each name reported: in the branch run 311 of 312 ALL_CHECKS names are reported once, none never; the drawer check reports twice, as in main's run | pass | `r1-verifier/main-vs-branch.txt` |
| equivalence by AST: main's file with each ALL_CHECKS[<constant>] (282) replaced by its name matches the branch in 184 of 192 top-level statements; 1 differs only in its docstring, 7 are the hand-edited loop, helper and launch-failure sites | pass | `r1-verifier/ast-equiv.txt` |
| hand-edited sites: the 30 names the 12 loops and helper calls carry equal main's computed indexes, in order | pass | `r1-verifier/loop-sites.txt` |
| no new loop variable (name, check_name, upload_check, events_check) is read or written elsewhere in its function | pass | `r1-verifier/shadowing.txt` |
| launch-failure loop: with an `open` that exits 1 first on PATH, main and branch print the same 312 rows (launch FAIL, then 311 not-run rows), every name once | pass | `r1-verifier/launch-failure.txt` |
| tests-untouched: abx/tests unchanged after f168c5a9 (the tests commit only adds test_it_check_names.py); the t_abx.py changes (-371 +889) are ruled accepted in DECISIONS.md ('Ruling: the #374 changed lines', r1 verifier) | pass | `r1-verifier/tests-diff-summary.txt` |
| no new automation tell: the diff touches no abx/abx code, test_allowlist.py, TELLS.md or skills/ | pass | `r1-verifier/tests-diff-summary.txt` |
| focus and frontmost checks | not-exercised | screen locked before both runs (screen-state-branch.txt, screen-state-main.txt: com.apple.loginwindow); 23 lock-forced NOT-EXERCISED rows in each run; the diff touches no launch or focus code |

Findings:
- **V374-1** (should-fix) The guard against two call sites reporting one check (#17 G4-1) is gone. test_it_check_ids.py counts only ALL_CHECKS[<constant>] reads, so with none left it passes on any file. A second check() call that reports an existing name fails main's unit suite (test_no_two_call_sites_report_the_same_check) and passes the branch's, and at run time a name reported twice prints no FAIL. DECISIONS.md and REPORT.md say a copied call is caught; that holds only when the copy replaces a call, not when it is added. Not classed as Severity (a): both runs of t_abx.py print the same rows (main-vs-branch.txt); the difference is which unit test catches a future edit. — guard-mutations.txt: 'main + a second call site for ALL_CHECKS[4]: pytest exit 1 ... FAILED .../test_it_check_ids.py::test_no_two_call_sites_report_the_same_check' and 'branch + a second call site for 'snapshot: display:none honeypot not listed': pytest exit 0'
- **V374-2** (should-fix) test_every_all_checks_name_is_written_outside_the_list counts every string constant, and the names 'back' (23 constants outside the list), 'text' (37) and 'screenshot' (3) are also abx command words. A typo in check("back", ...) or a copied call that keeps the name 'back' in place of 'text' passes the unit suite; only the run-time #270 guard reports the name as not reported. The coder's static_names.py counts those three names only as check() first arguments, so REPORT.md's 'Each of the 312 names is written exactly once outside the list' holds only with that unstated exception. — guard-mutations.txt: 'branch, check("back", ...) renamed check("bakc", ...) (a typo in the call): pytest exit 0' and 'branch, check("text", ...) renamed check("back", ...) ...: pytest exit 0'; r1-coder/static_names.py: shared = {... "back", "text", "screenshot"}

Nits:
- **V374-3** The coder's merge proof resolves the conflict with `git merge-file --union`; the same result holds with `git merge` and both lines kept by hand (merge-git.txt), so REPORT.md can cite either. — merge-git.txt

### rf1-coder — coder round 2

gate: `{"gate": "fail", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": ["tests-untouched: this wave changes abx/tests only (test_it_check_ids.py -4 +7, test_it_check_names.py -4 +5 with the second test renamed test_every_all_checks_name_has_a_call_site); t_abx.py is unchanged since 9fdd9dbc. The changed lines are not yet ruled in DECISIONS.md (finding C374-3)"], "not_exercised": ["integration t_abx.py and the main-vs-branch regression run"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite with the rf1 test edits (cd abx && uv run pytest -q -n 12): 1211 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| tests-untouched: this wave changes abx/tests only (test_it_check_ids.py -4 +7, test_it_check_names.py -4 +5 with the second test renamed test_every_all_checks_name_has_a_call_site); t_abx.py is unchanged since 9fdd9dbc. The changed lines are not yet ruled in DECISIONS.md (finding C374-3) | fail | `rf1-coder/tests-diff.txt` |
| integration t_abx.py and the main-vs-branch regression run | not-exercised | the brief assigns the full t_abx.py run to the verifier after this wave; stealth-check/ is unchanged since 9fdd9dbc, whose runs are r1-verifier/integration-branch.txt and r1-verifier/main-vs-branch.txt (tests-diff.txt shows no t_abx.py change) |

Findings:
- **C374-3** (blocking) Changed test lines awaiting the verifier's ruling (Severity e). Both tests now count the call sites of each ALL_CHECKS name (check()'s first argument, or a tuple element): the #17 test fails on two, the #374 name test on none. With these edits, a second call site, a misspelled or reused name (back and text included), a copied helper call or loop row, a misspelled loop-row name and a name changed in ALL_CHECKS alone each fail; before them, the r1 verifier's three edits passed (repro-before.txt). Each of the 312 names has one call site (call-sites.txt). — tests-diff.txt; repro-before.txt; guard-mutations.txt; call-sites.txt; unit.txt

Nits:
- **C374-4** Any tuple element counts as a call site and no list element does. A future tuple holding back, text or screenshot as a command word fails test_it_check_ids.py, and a name carried in a list fails the name test; both fail loudly, neither passes silently. Lists stay out because the leave-guard loop's row holds ["back"] (t_abx.py line 1085). The two tests repeat the same two-line walk, as each test_it_*.py parses t_abx.py on its own. — call-sites.txt; DECISIONS.md '#374 fix wave' Limit

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 75048f5c (cd abx && uv run pytest -q -n 12): 1211 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py on the branch at 75048f5c, lane A ports 9335/8771, screen locked, load 10.60: 308 PASS, 0 FAIL, 23 not exercised (all lock-forced), 1623 INFO, exit 0 | pass | `r2-verifier/integration-branch.txt` |
| main-vs-branch regression run: this round's branch run against the r1 verifier's run of main 5aee27ca (origin/main has not moved; same lane and ports): 331 gating rows equal in name, order and status, all 1954 rows equal in name and order once ref ids are masked, no FAIL and no never-reported name on either side | pass | `r2-verifier/main-vs-branch.txt` |
| main-vs-branch, the r1 findings' reproductions: a second call site for an existing name and a call pointed at another check's name fail the unit tests on both main 5aee27ca and the branch; both sides pass unchanged | pass | `r2-verifier/guard-mutations.txt` |
| issue proof, merge with real git at 75048f5c: branches X and Y each append a name and one check() call; the only conflict is the two appended ALL_CHECKS lines; both calls are unchanged in the merge, each new name has one call site, and the rf1 name tests pass on the merged tree (3 passed) | pass | `r2-verifier/merge-git.txt` |
| issue proof, each name reported: in the branch run 311 of 312 ALL_CHECKS names are reported once and none never; the drawer check reports its one name twice, as in main's run | pass | `r2-verifier/main-vs-branch.txt` |
| fix wave's own claim: each of the 312 ALL_CHECKS names has exactly one call site (282 check() first arguments, 30 tuple elements), counted independently | pass | `r2-verifier/call-sites.txt` |
| tests-untouched: since tests commit f168c5a9 the branch changes t_abx.py (bd886d55, ruled by the r1 verifier) and the two name tests (71561819: test_it_check_ids.py -4 +7, test_it_check_names.py -4 +5); no merge commit; the 71561819 lines are ruled accepted in DECISIONS.md ('Ruling: the #374 fix wave's changed lines in the two name tests', r2 verifier) | pass | `r2-verifier/tests-diff.txt` |
| no new automation tell: abx/abx at HEAD has the same tree as main 5aee27ca (bbcfc96b); the fix wave touches only abx/tests, DECISIONS.md and evidence | pass | `r2-verifier/main-vs-branch.txt` |
| focus and frontmost checks | not-exercised | screen locked before the run (screen-state.txt: com.apple.loginwindow); 23 lock-forced NOT-EXERCISED rows in integration-branch.txt; the diff touches no launch or focus code |

Nits:
- **V374-R2-1** Any tuple element counts as a call site, so a check() call removed while its name stays in an unrelated tuple passes both name tests. Main has no name test, so the same removal passes main's unit suite too, and the run-time #270 guard reports the name as not reported. Not worse than main. The rf1 coder's C374-4 records the same limit. — guard-mutations.txt: "probe: check('text') call removed, 'text' left only in an unrelated tuple (silent gap expected): pytest exit 0"

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at cf371bcb (cd abx && uv run pytest -q -n 12): 1211 passed, exit 0 | pass | `r1-review/unit.txt` |

Findings:
- **R374-1** (should-fix) The PR body still says the fix wave's name-test edits 'await the next ruling (blocking finding C374-3)'. The r2 verifier ruled them accepted (DECISIONS.md:5325 'Ruling: the #374 fix wave's changed lines in the two name tests'), and REPORT.md already says so. A gatekeeper or user reading the PR sees an open blocking finding that is closed. — pr-body.txt line 24: "accepted the `t_abx.py` changes; the fix wave's name-test edits await the next ruling (blocking finding C374-3)." (head cf371bcb); DECISIONS.md:5325

Nits:
- **R374-2** The launch-failure loop recomputes `reported = {name for _, name, *_ in RESULTS}` and filters ALL_CHECKS by it, the same set fail_unreported() builds at line 111. Two copies of 'which names are still unreported' can drift. — t_abx.py:111 `reported = {name for _, name, *_ in RESULTS}`; t_abx.py:4336-4337 `reported = {name for _, name, *_ in RESULTS}` / `for name in (n for n in ALL_CHECKS if n not in reported):`
- **R374-3** The definition of a call site (check()'s first argument, or any tuple element) and the ALL_CHECKS lookup are written twice, in two files, with different expressions. A later edit to one (for example letting list elements count) leaves the other test on the old rule. — test_it_check_ids.py:14-15 and test_it_check_names.py:20-21 hold the same `sites = [n.args[0] for n in ast.walk(...) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "check" and n.args] + [e for n in ast.walk(...) if isinstance(n, ast.Tuple) for e in n.elts]`

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py and the main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at a171da6c, which this wave leaves unchanged outside evidence/ (cd abx && uv run pytest -q -n 12): 1211 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests-untouched: since tests commit f168c5a9 the branch has no merge commit, and its test changes are bd886d55 (t_abx.py, ruled by the r1 verifier) and 71561819 (the two name tests, ruled by the r2 verifier); this wave changes no line in abx/tests or stealth-check/t_abx.py | pass | `rvf1-coder/tests-diff.txt` |
| integration t_abx.py and the main-vs-branch regression run | not-exercised | the brief assigns the t_abx.py run to the verifier after this wave; this wave changes only the PR body, REPORT.md and this folder (tests-diff.txt: empty diff for abx/tests and stealth-check/t_abx.py; abx/abx untouched) |

### rvf1-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py and the main-vs-branch regression run at 3e79cdae"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R374-1 fixed: the live PR #480 body at head 3e79cdae matches neither 'C374-3' nor 'await the next ruling' (grep exit 1); its Blast Radius now says verifier rulings in DECISIONS.md accept both test changes (r1 t_abx.py, r2 name tests), and both ruling headings exist at DECISIONS.md:5282 and :5325 with 'Ruling: accepted.'; the body is 40 lines with Why, What changed, Scope, Tradeoffs, Blast Radius, Verification in order | pass | `rvf1-verifier/r374-1-recheck.txt` |
| fix wave's own diff cf371bcb..3e79cdae changes only files under evidence/ (diff outside evidence/ is empty); origin/main 5aee27ca is already in the branch | pass | `rvf1-verifier/fix-wave-scope.txt` |
| full unit suite at 3e79cdae (cd abx && uv run pytest -q -n 12): 1211 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched: no merge commit since tests commit f168c5a9; test changes are bd886d55 (ruled r1) and 71561819 (ruled r2) only; this wave changes no line in abx/tests or stealth-check/t_abx.py | pass | `rvf1-verifier/tests-diff.txt` |
| integration t_abx.py and the main-vs-branch regression run at 3e79cdae | not-exercised | the brief exempts a fix wave that changed only docs or evidence: cf371bcb..HEAD changes only evidence/, and since the r2 verifier's integration and main-vs-branch run at 75048f5c only DECISIONS.md changed outside evidence/ (fix-wave-scope.txt); that run is r2-verifier/integration-branch.txt and r2-verifier/main-vs-branch.txt |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at e1b69ead (cd abx && uv run pytest -q -n 12): 1211 passed, exit 0 | pass | `r2-review/unit.txt` |
| no line of t_abx.py at e1b69ead reads ALL_CHECKS by subscript; its 312 names are distinct; every non-list constant name passed to check() was already a literal on main (8 INFO calls with gating=False, and one gating name at t_abx.py:4315/4319) | pass | `r2-review/call-names.txt` |

Findings:
- **R2-1** (should-fix) A new gating check() call whose name is never appended to ALL_CHECKS passes both name tests. The name tests check one direction only: each ALL_CHECKS name needs a call site, but a call-site name need not be in ALL_CHECKS. On main the same omission is loud, since check(ALL_CHECKS[312], ...) raises IndexError when the list has 312 names. On the branch the check runs and reports, but the #270 end-of-run guard never covers it, so if its call later stops running the run still exits 0. The PR body's Tradeoffs line 'the name tests fail when the two drift apart' holds for a renamed or removed call, not for a call added without its list entry. — unlisted-call.txt: 'Edit: a new gating check() call whose name is NOT appended to ALL_CHECKS' -> '3 passed in 0.18s' / 'pytest exit=0'; main's convention: 'check(ALL_CHECKS[312], ...) -> IndexError: list index out of range'. call-names.txt lists the one gating name already outside the list on main: 'focus: frontmost app restored after new-tab click' (t_abx.py:4315, 4319).

Nits:
- **R2-2** The Gates tables stop at rvf1-coder. The rvf1-verifier verdict committed in e1b69ead is not in REPORT.md, so a reader on GitHub does not see the last verifier round. — REPORT.md headings: last is '### rvf1-coder — coder round 1' (line 328); evidence/issues/374-check-by-name/rvf1-verifier/verdict.json exists at e1b69ead.
