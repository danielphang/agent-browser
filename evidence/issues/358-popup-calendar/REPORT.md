# #358 Popup calendar journey: pick check-in and check-out in a two-month date-range picker

Written by the round 1 coder at `2365307d`. Later rounds add their sections below.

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

## Defect found on the way

A ref from the snapshot before Next month clicks the button the page rewrote for February. The ref named
`Choose Monday, January 18th, 2027` picked 2027-02-22, and abx printed `ok`, 3 of 3 fresh loads
(`r1-coder/old-ref-head.txt`, rerunnable with `r1-coder/old_ref.py`). An open issue (#355) describes this case for a
result list, so no new issue is filed. The branch changes no abx code; the SKILL.md recipe says to take a new
snapshot after Next or Previous month.

## Unproven or not exercised

- The focus checks and the prerender check: the screen was locked (`r1-coder/screen-state.txt`), so 11 checks are
  not exercised. The diff touches no launch, focus or prerender code.
- A main-vs-branch run: main and the branch run the same abx, and the new checks need the new fixture.
- Real calendars: the fixture follows the issue's description; no real site was used.

## Checks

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

