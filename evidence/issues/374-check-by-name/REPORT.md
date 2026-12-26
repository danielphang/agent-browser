# Report: each integration check passes its own name to `check()` (#374)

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
  position, and when a name in `ALL_CHECKS` is written nowhere else in the file.

No check's condition, detail, design tag or order changed, and no abx code changed.

## Proof

- Red, then green. On the tests commit both new tests failed: 297 reads of `ALL_CHECKS` by position, and 309 names
  written nowhere outside the list (`r1-coder/red.txt`). On the branch the whole unit suite passed
  (`r1-coder/unit.txt`: `1211 passed`).
- The same checks, by name. With each `ALL_CHECKS[k]` in main's file replaced by its name, main and the branch differ
  only at the hand-edited sites, the launch-failure loop and the two docstrings (`r1-coder/equivalence.txt`:
  `changed lines: -32 +33`). Each of the 312 names is written exactly once outside the list, and the 30 names the
  loops and helpers carry match main's indexes for those sites in order (`r1-coder/static-names.txt`).
- The tests catch the failure. A positional read put back, a copied call that keeps another check's name, and a name
  changed in `ALL_CHECKS` alone each fail `test_it_check_names.py` (`r1-coder/mutations.txt`).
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
- The main-vs-branch comparison uses an earlier run of main's code (the #149 rvf1 verifier's, at b5b6ec71); no run
  of main 5aee27ca was made in this round.

## Decisions made without the user

- Names as text in each call; the issue also offered short keys looked up in a dict. Keys would have needed 312 new
  identifiers, and two branches picking the same next key would collide at merge (inferred; recorded in
  `DECISIONS.md`).
- `abx/tests/test_it_check_ids.py` stays. It counts `ALL_CHECKS` reads by constant index, so it now counts nothing
  and passes; removing it is a changed test line for the verifier to rule on (nit C374-2).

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
