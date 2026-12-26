# #358 Popup calendar journey: pick check-in and check-out in a two-month date-range picker

The round 1 coder wrote this report at `2365307d`. The gatekeeper updated it at the final head (`ccc5981a`, merge base
`6d55cbdd`, which is `origin/main`) and regenerated the checks tables from every round's `verdict.json`.

## What changed

The integration run now drives a popup date-range picker on a local page, and SKILL.md tells an agent how to use
one.

- `stealth-check/www/calendar.html` fixes "today" at 2026-12-18. A click on its read-only `Check-in – Check-out`
  field opens a popup with December 2026 and January 2027, a Previous month button (disabled on the first month) and
  a Next month button. Each day is a button named by its full date (`Choose Monday, February 15th, 2027`) while the
  cell shows `15`. A past day is named `Not available …`, is `aria-disabled`, and the page ignores a click on it.
  The second day picked closes the popup, fills the field (`Feb 15, 2027 – Feb 18, 2027`) and writes the hidden
  `checkin` and `checkout` inputs, which the page shows as `checkin=2027-02-15 checkout=2027-02-18`. A log line shows
  each click's target and each month change (`clicks=field,next,day:2027-02-15,day:2027-02-18
  views=2026-12,2027-01:next end`). With `?typed`, the page shows two text fields that take `MM/DD/YYYY` and write
  the same inputs.
- `stealth-check/t_abx.py` gets `check_calendar` with four checks (250 to 253), after the shortcut checks and before
  the probe-wide checks, so those cover the calendar pages too.
- `skills/browser/SKILL.md` gets a **Popup calendars** page pattern: click the field, find the day by its full date
  with `snapshot --find`, take a new snapshot after Next or Previous month before clicking a day, and read the dates
  back from the field's value.
- A review fix wave (`973c0346`) made the recipe quote what `snapshot --find "February 15"` prints on this
  calendar: the day's gridcell line, then its button line. The recipe says to click the button's ref, that
  `(disabled)` shows only on the button line of a day you cannot pick, and that a click on such a day can print `ok`
  while the page ignores it. The first reviewer asked for this (should-fix R358-1).
- `DECISIONS.md` records why the fixture rewrites its day buttons in place and marks past days `aria-disabled`.
- No file under `abx/` changes (`r1-coder/abx-vs-main.txt`).

## Proof

- **Red.** The tests commit (`8587327d`) adds 70 lines to `t_abx.py` and removes none. Run alone at that commit, with
  no fixture in the tree, all four checks fail (`r1-coder/red.txt`).
- **The journey.** In 3 of 3 fresh loads, `click` the field, `snapshot`, `click` Next month, `snapshot`, then `click`
  the refs that snapshot gave February 15th and 18th: all 11 commands exit 0, the page shows
  `checkin=2027-02-15 checkout=2027-02-18`, and the field reads back `Feb 15, 2027 – Feb 18, 2027`
  (`r1-coder/integration.txt` line 192).
- **The click log.** In those runs the page logged the field, Next month and the two days and nothing else, and one
  month change, through Next (line 193).
- **Find by full-date name.** `abx snapshot --find "February 15"` lists one button, `Choose Monday, February 15th,
  2027`, with the ref the full snapshot gave it. The snapshot after the field click marks Previous month and
  December 17th `(disabled)` and December 18th not (line 194).
- **The typed variant.** `abx type` of `02/15/2027` into Check-in and `02/18/2027` into Check-out reaches the same
  values, 3 of 3 fresh loads (line 195).
- **The click-log check catches what the result check misses.** In a mutant whose Next button also advances on
  mousedown, the journey check stays green and the click-log check fails with
  `views=2026-12,2027-01:next,2027-02:next` (`r1-coder/mutation.txt`, `r1-coder/mutation-next-twice.diff`).
- **Full integration run** at `2365307d`, lane A2, screen locked: 251 PASS, 0 FAIL, 11 not exercised, exit 0. The
  probe-wide checks pass, and B5, A11 and B3 read all 6 calendar loads (lines 223-234).
- **Unit suite** at `2365307d`: 1011 passed (`r1-coder/unit.txt`).
- **Tests untouched.** `git diff 8587327d -- abx/tests stealth-check/t_abx.py` is empty (`r1-coder/tests-untouched.txt`).
  Before its first push the branch was rebased once: `origin/main` gained ten checks at 240 to 249 (#181), so the
  tests commit moved from `bd18e951` (checks 240 to 243) to `8587327d` (250 to 253). The range-diff in the same file
  shows the index change and nothing else. Every run above was redone at the new head.

- **The recipe text after the fix wave.** At `0ceda2ac`, on calendar.html, 3 fresh loads: `--find "February 15"`
  lists the gridcell line, then the button line indented under it; December 17th's button line carries `(disabled)`
  and its gridcell line has no mark; a click on either of December 17th's refs prints `ok` and the page takes no date;
  the button refs pick 2027-02-15 to 2027-02-18 and the field reads back `Feb 15, 2027 – Feb 18, 2027`
  (`rvf1-verifier/r358-1.txt`, 4 PASS, 0 FAIL).
- **Main against the branch.** The same 15-load script on `origin/main` with the fixture copied in and on the branch
  gives identical PASS and FAIL lines and identical page results (`r1-verifier/main-vs-branch.txt`). Both runs fail
  the same line, the old-ref case below.
- **At the final head.** `git merge origin/main` found nothing to merge. The unit suite passes, 1011 tests
  (`rebased-tests.txt`). The branch's own commits since the tests commit change no line in `abx/tests` or
  `stealth-check/t_abx.py`, and the branch has no merge commit (`tests-untouched.txt`). Every `verdict.json` gates
  pass or pass-with-fixes (`gates.txt`).

## Defect found on the way

A ref from the snapshot before Next month clicks the button the page rewrote for February. The ref named
`Choose Monday, January 18th, 2027` picked 2027-02-22, and abx printed `ok`, 3 of 3 fresh loads
(`r1-coder/old-ref-head.txt`, rerunnable with `r1-coder/old_ref.py`). An open issue (#355) describes this case for a
result list, so no new issue is filed. The branch changes no abx code; the SKILL.md recipe says to take a new
snapshot after Next or Previous month.

## Unproven or not exercised

- The focus checks and the prerender check: the screen was locked (`r1-coder/screen-state.txt`), so 11 checks are
  not exercised. The diff touches no launch, focus or prerender code.
- The full integration run was last made at `d4c01ae7` (`r1-verifier/integration.txt`: 251 PASS, 0 FAIL). Since
  then the branch changed only `skills/browser/SKILL.md` and evidence files, which `t_abx.py` does not read.
- Real calendars: the fixture follows the issue's description; no real site was used.

## Deferred

Three reviewer nits stay open in follow-up issue #404, each with its claim, evidence path and suggested fix:

- The recipe quotes the gridcell and button lines on one line, so their indentation does not show (R2-358-2).
- The text of check 252 says "the past days", and its code looks at December 17th only (R2-358-3).
- `page()` in `check_calendar` returns a positional list, and one ref is computed twice (R358-2).

The old-ref defect stays with open issue #355.

## Decisions made without you

- The fixture rewrites its day buttons in place on Next and marks past days `aria-disabled` (`DECISIONS.md`, the
  #358 entry).
- The PR merges with the three nits above deferred to #404 (`DECISIONS.md`, the #358 gatekeeper entry).

## Checks

Gate results for every round: `gates.txt`. Unit suite at the final head: `rebased-tests.txt`.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "focus checks (launch frontmost restore, focus steal, 7 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 2365307d: 1011 passed; abx/ has no diff against the merge base 6d55cbdd | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 2365307d, screen locked: 251 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| issue proof, journey (check 250, integration.txt line 192): in 3 of 3 fresh loads, click the field, snapshot, click Next month, snapshot, click the refs of Feb 15 and Feb 18 from that snapshot; all 11 commands exit 0, the page shows checkin=2027-02-15 checkout=2027-02-18 and the field reads back `Feb 15, 2027 – Feb 18, 2027` | pass | `r1-coder/integration.txt` |
| issue proof, click log (check 251, line 193): in those runs the page logged clicks=field,next,day:2027-02-15,day:2027-02-18 and views=2026-12,2027-01:next: no click on a disabled day, one month change, through Next | pass | `r1-coder/integration.txt` |
| issue proof, find by full-date name (check 252, line 194): `snapshot --find "February 15"` lists one button, `Choose Monday, February 15th, 2027`, with the full snapshot's ref; the snapshot after the field click marks Previous month and December 17th (disabled) and December 18th not | pass | `r1-coder/integration.txt` |
| issue proof, typed variant (check 253, line 195): on calendar.html?typed, `type` 02/15/2027 into Check-in and 02/18/2027 into Check-out gives checkin=2027-02-15 checkout=2027-02-18, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof, probe-wide gates: A1, B1, C1, B2, B5, C7/C11, C2, C10, A4, A11 and B3 pass, with the 6 calendar loads (cal0-2, caltyped0-2) among the pages B5, A11 and B3 read (lines 223-234) | pass | `r1-coder/integration.txt` |
| issue proof, SKILL.md: a Popup calendars page pattern says to open the field, find the day by its full-date name with snapshot --find, snapshot again after Next or Previous, and read the field back | pass | `r1-coder/fixture-and-docs-diff.txt` |
| tests-untouched: `git diff 8587327d -- abx/tests stealth-check/t_abx.py` is empty; the tests commit adds 70 lines and removes none; no merge commits (the branch was rebased once before its first push, range-diff included) | pass | `r1-coder/tests-untouched.txt` |
| main-vs-branch regression run | not-exercised | the branch changes no file under abx/ (abx-vs-main.txt), so main and the branch run the same abx; the branch's full integration run runs every check main has, and the 4 new checks need the new fixture |
| focus checks (launch frontmost restore, focus steal, 7 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 11 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, 7 new-tab focus restores, abx tabs frontmost) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at d4c01ae7 (cd abx && uv run pytest -q): 1011 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at d4c01ae7, screen locked: 251 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `r1-verifier/integration.txt` |
| issue proof: checks 250-253 pass in my run (integration.txt lines 192-195): journey to checkin=2027-02-15 checkout=2027-02-18 with field read-back, 3 of 3; click log field,next,day:2027-02-15,day:2027-02-18 and one month change through Next; Previous month and December 17th (disabled), December 18th not, and snapshot --find "February 15" gives the full-snapshot ref; typed variant 3 of 3 | pass | `r1-verifier/integration.txt` |
| issue proof: probe-wide checks A1, B1, C1, B2, B5, C7/C11, C10, A4, A11, B3 pass with all 6 calendar loads read (B5 lists 6 calendar.html rows; A11 and B3 list cal0-2 and caltyped0-2) | pass | `r1-verifier/integration.txt` |
| issue proof: the SKILL.md recipe run literally on local pages, 3 fresh loads each: snapshot --find after Next with no full snapshot picks the range and the field reads back `Feb 15, 2027 – Feb 18, 2027` (readonly); Next, Next, Previous then the two days logs views=2026-12,2027-01:next,2027-02:next,2027-01:prev; the gridcell refs that --find also lists pick the same range; a click on the aria-disabled December 17th leaves checkin/checkout empty (the fifth line, old_ref, is the known #355 reproduction and fails on main identically) | pass | `r1-verifier/paths-branch.txt` |
| issue proof: SKILL.md has a Popup calendars pattern (open the field, find the day by full-date name with --find, Next or Previous then a new snapshot, read the field back) | pass | `r1-verifier/skill-recipe.txt` |
| tests-untouched: git log -p --first-parent --no-merges 8587327d..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits; the branch's test diff against origin/main is 70 added lines, 0 removed; no file under abx/ changes | pass | `r1-verifier/tests-untouched.txt` |
| main-vs-branch regression run: the same verify_paths.py (15 fresh loads) on origin/main 6d55cbdd with the fixture copied in and on the branch: identical PASS/FAIL lines (4 PASS, 1 FAIL each, the FAIL being the #355 old-ref case) and identical page results in all 15 runs | pass | `r1-verifier/main-vs-branch.txt` |
| focus checks (launch frontmost restore, focus steal, 7 new-tab focus restores, abx tabs frontmost) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 11 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run at this head"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at d69a189e (cd abx && uv run pytest -q): 1011 passed | pass | `r1-review/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges 8587327d..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits; the tests commit adds 70 lines to t_abx.py and removes none; no file under abx/ differs from origin/main | pass | `r1-review/tests-untouched.txt` |
| issue proof: checks 250-253 PASS in the verifier's integration run at d4c01ae7 (fixture and t_abx.py unchanged since), and the transcript shows the journey, the click log, --find and the typed variant as the checks claim; every day button name in the run matches the real weekday, ordinal suffix and past/future status (day-names.txt is my check over ../r1-verifier/it/transcript.txt; the PASS lines are ../r1-verifier/integration.txt lines 192-195) | pass | `r1-review/day-names.txt` |
| integration run at this head | not-exercised | reviewer role reads the diff; d69a189e adds only verifier evidence over d4c01ae7, where the verifier's run gave 251 PASS, 0 FAIL (../r1-verifier/integration.txt) |

Findings:
- **R358-1** (should-fix) The recipe says `snapshot --find "February 15"` lists `- button "Choose Monday, February 15th, 2027" [e220]` and that a day you cannot pick is marked `(disabled)`. On this calendar --find prints `- dialog "Choose dates"`, then `- gridcell "Choose Monday, February 15th, 2027"`, then the button indented under it, and the `(disabled)` mark sits only on the button line: the gridcell line of past December 17th has no mark. SKILL.md:193 tells agents a date picker's days are `gridcell` lines carrying `(disabled)`. An agent that takes the first matching line, as the recipe's own quote invites, sees no mark on an unavailable day, and a click on that gridcell prints ok while the page ignores it (verifier's disabled path). This extends the verifier's nit V358-1; the fix is one sentence. — ../r1-verifier/it/transcript.txt lines 16280-16287 (--find output: dialog, gridcell, button) and 16011-16012 (`- gridcell "Not available Thursday, December 17th, 2026" [e2665]` with no mark, `- button "…" (disabled) [e2666]`); ../r1-verifier/paths-branch.txt (verifier disabled: gridcell click prints ok, page logs disabled:2026-12-17, checkin empty)

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py full run at this head", "main-vs-branch regression run", "focus checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| issue proof, the SKILL.md Popup calendars recipe as it now reads, lane A2 (CDP 9350, web 8871) at 4a7f053a plus the SKILL.md edit, 3 fresh loads: `snapshot --find "February 15"` lists `  - gridcell "Choose Monday, February 15th, 2027" [e219]` then `    - button "…" [e220]` (the refs the recipe quotes), and the same pair for February 18th; December 17th's gridcell line has no mark and its button line reads `- button "Not available Thursday, December 17th, 2026" (disabled) [e94]`; a click on that button ref prints `ok` while the page takes no date (click log field,disabled:2026-12-17); clicking the button refs --find gave picks 2027-02-15 to 2027-02-18 and the field reads back `Feb 15, 2027 – Feb 18, 2027`, all 14 commands exit 0. 4 PASS, 0 FAIL, exit 0 | pass | `rvf1-coder/recipe.txt` |
| full unit suite (cd abx && uv run pytest -q) with the SKILL.md edit: 1011 passed | pass | `rvf1-coder/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges 8587327d..HEAD -- abx/tests stealth-check/t_abx.py is empty, the working tree changes no test file, no merge commits; the wave's only change is 6 added and 2 removed lines in skills/browser/SKILL.md | pass | `rvf1-coder/tests-untouched.txt` |
| integration t_abx.py full run at this head | not-exercised | the wave changes only skills/browser/SKILL.md, which t_abx.py does not read; abx/, stealth-check/t_abx.py and stealth-check/www/ are unchanged since the r1 verifier's full run at d4c01ae7 (251 PASS, 0 FAIL, ../r1-verifier/integration.txt). The recipe run above drives the calendar page at this head |
| main-vs-branch regression run | not-exercised | the wave changes no file under abx/ or stealth-check/; the r1 verifier's main-vs-branch run at d4c01ae7 stands (../r1-verifier/main-vs-branch.txt) |
| focus checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; the recipe run has no focus check and the wave touches no launch or focus code |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify-after-review-fix", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py full run at this head", "main-vs-branch regression run", "focus checks"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R358-1 fixed: the new Popup calendars text holds on calendar.html at 0ceda2ac, lane A2 (CDP 9350, web 8871), 3 fresh loads, my own script (check_r358_1.py). `snapshot --find "February 15"` prints the dialog line, then `  - gridcell "Choose Monday, February 15th, 2027" [e219]`, then `    - button "Choose Monday, February 15th, 2027" [e220]` indented under it (first load gives the exact refs SKILL.md quotes); December 17th prints `- gridcell "Not available Thursday, December 17th, 2026" [e93]` with no mark and `- button "Not available Thursday, December 17th, 2026" (disabled) [e94]`; a click on December 17th's gridcell ref and on its button ref each print `ok` while the page takes no date (click log disabled:2026-12-17 twice, checkin and checkout empty); clicking the button refs gives checkin 2027-02-15, checkout 2027-02-18 and the field reads back `Feb 15, 2027 – Feb 18, 2027`; all 15 commands exit 0. 4 PASS, 0 FAIL, 1 INFO, exit 0 | pass | `rvf1-verifier/r358-1.txt` |
| full unit suite (cd abx && uv run pytest -q) at 0ceda2ac: 1011 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges 8587327d..HEAD -- abx/tests stealth-check/t_abx.py is empty, no merge commits since the tests commit, the working tree changes no test file | pass | `rvf1-verifier/tests-untouched.txt` |
| integration t_abx.py full run at this head | not-exercised | browser behaviour did not change: git diff d4c01ae7..HEAD outside evidence/ is only skills/browser/SKILL.md (tests-untouched.txt), which t_abx.py does not read (grep SKILL stealth-check/t_abx.py finds nothing). The r1 verifier's full run at d4c01ae7 stands (../r1-verifier/integration.txt); r358-1.txt drives calendar.html through abx at this head |
| main-vs-branch regression run | not-exercised | the fix wave changes no file under abx/ or stealth-check/ (tests-untouched.txt); the r1 verifier's main-vs-branch run at d4c01ae7 stands (../r1-verifier/main-vs-branch.txt) |
| focus checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; the R358-1 run has no focus check and the wave touches no launch or focus code |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run at this head", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at f2644dc7 (cd abx && uv run pytest -q): 1011 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges 8587327d..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits; the branch's merge base is origin/main 6d55cbdd (main has not moved); the code diff is 204 added lines and none removed across DECISIONS.md, SKILL.md, t_abx.py (70) and calendar.html, nothing under abx/; ALL_CHECKS has 254 entries and index 250 is the first calendar check | pass | `r2-review/tests-untouched.txt` |
| issue proof: checks 250-253 PASS in the r1 verifier's full run (251 PASS, 0 FAIL) at d4c01ae7, and t_abx.py, calendar.html and abx/ are unchanged since (tests-untouched.txt); the fix wave's SKILL.md text matches what abx prints on calendar.html at 0ceda2ac, 3 of 3 fresh loads (rvf1 verifier: gridcell line unmarked, button line (disabled), --find lists gridcell then button, the button refs pick 2027-02-15 to 2027-02-18 and the field reads back) | pass | `r2-review/../r1-verifier/integration.txt` |
| integration run at this head | not-exercised | reviewer role reads the diff; since the r1 verifier's full run at d4c01ae7 (../r1-verifier/integration.txt, 251 PASS, 0 FAIL) the branch changed only skills/browser/SKILL.md and evidence files, which t_abx.py does not read |
| main-vs-branch regression run | not-exercised | no file under abx/ differs from origin/main (tests-untouched.txt); the r1 verifier's main-vs-branch run at d4c01ae7 stands (../r1-verifier/main-vs-branch.txt) |
