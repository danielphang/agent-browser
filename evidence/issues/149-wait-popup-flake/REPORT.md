# Report: the wait-popup check no longer depends on Chrome's popup blocker (#149)

## What changed

The `t_abx.py` check "tab the page opened during `wait --text` is adopted by the next command" (#34) failed now and
then because Chrome blocked the page's tab. Two changes take the popup blocker out of it:

- `t_abx.py` writes a popup exception for the probe origin (`BASE`) into the throwaway profile's
  `Default/Preferences`, next to the download folder it already sets (#290).
- `stealth-check/www/waitpopup.html` opens its tab 6 s after the click (was 4 s) and shows `Opener done` at 8 s (was
  6 s). By 6 s the click's user activation has ended, so the tab opens only through the profile exception. If that
  exception ever stops working, the check fails in every run.

The check's detail line now starts with `page's tab opened=<bool>`, read from `/json/list`, so a failure says whether
the page opened a tab at all. No abx code changed, and no CDP method was added.

## Cause

These runs were made on main (53cfd545) before any change, with an instrumented copy of the page
(`r1-coder/exp149.html`, `r1-coder/exp149.py`) and the screen locked:

- After `click` returned, the page read `document.visibilityState` as `hidden`, and its timers fired on one-second
  ticks. The 4 s popup timer fired 4561 to 4853 ms after the click in 9 runs (`r1-coder/exp-main-4000.txt`,
  `r1-coder/exp-main-lifespan.txt`).
- The page read `navigator.userActivation.isActive` as true at 4853 ms at the latest and as false from 5485 ms after
  the click (`r1-coder/exp-main-lifespan.txt`, run 1: `'el': 4561, 'act': True` then `'el': 5485, 'act': False`).
- A `window.open` 6 s after the click was blocked in 3 of 3 runs without the exception and opened in 3 of 3 with it:

```
exp-6000-block.txt: {'at': 'popup', 'due': 6000, 'el': 6667, 'act': False, 'opened': False, 'vis': 'hidden'}
exp-6000-allow.txt: {'at': 'popup', 'due': 6000, 'el': 6503, 'act': False, 'opened': True, 'vis': 'hidden'}
```

The timer fired 4561 to 4853 ms after the click, and the activation ended between 4853 and 5485 ms, so a timer
that fired after that end got the tab blocked.

## Proof

- Red: on the tests commit (336af9ae), the check failed in 3 of 3 runs, each with the page's tab never opened
  (`r1-coder/red.txt`): `FAIL wait: tab the page opened during ... — page's tab opened=False; click exit=0 (2.7s)
  new tab=False; wait exit=0 (6.9s) new tab=False`.
- Green: with the profile exception the check passed in 10 of 10 runs (`r1-coder/green.txt`). These ran with the
  fix uncommitted on the tests commit; the fix commit (b54ccb36) holds it unedited.
- Main against the branch, alternating on one lane: origin/main (53cfd545) passed 7 of 8, and the branch (b54ccb36)
  passed 8 of 8 (`r1-coder/main-vs-branch.txt`). Main's failing run logged no `?popup=1` request
  (`r1-coder/main-fail-headers.txt`: `# GETs with popup=1: 0`), the failure the issue reports.
- Flake rate on main in this session: 2 failures in 12 solo runs of the check, the 8 above and 4 in
  `r1-coder/windows.txt`. The second failure also logged no `?popup=1` request
  (`r1-coder/main-fail-headers.txt`, last line).
- The full `t_abx.py` run on the branch passed: `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`,
  with `page's tab opened=True` on the #34 check (`r1-coder/integration.txt`).
- The unit suite passed: `1209 passed` (`r1-coder/unit.txt`).

## Unproven or not exercised

- The focus and frontmost checks did not run: the screen was locked (`com.apple.loginwindow`) before every run
  (`r1-coder/screen-state.txt`), 23 NOT-EXERCISED lines. The diff touches no launch or focus code.
- The changed `t_abx.py` lines (the Preferences line in b54ccb36, and the check's docstring in the tests commit) need
  the verifier's ruling in `DECISIONS.md` (finding C149-1, `r1-coder/tests-diff.txt`).

## Decisions made without the user

- The throwaway test Chrome allows popups on the probe origin, and the page opens its tab after the click's user
  activation has ended. Recorded in `DECISIONS.md` under the #149 heading.

## Nits

- The check's docstring says Chrome opens this tab "as a popup window". In 4 solo runs on main (3 that passed) and 1
  on the branch, `Browser.getWindowForTarget` gave the page and its tab the same window (`r1-coder/windows.txt`). The
  sentence predates this change, and main and the branch behave the same.

## Gates

### r1-coder — coder round 1

gate: `{"gate": "fail", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": ["tests-untouched: `git diff 336af9ae -- abx/tests stealth-check/t_abx.py` changes the Preferences line (fix commit b54ccb36), and the tests commit changed 4 docstring lines of check_wait_popup; neither is ruled in DECISIONS.md yet (finding C149-1)"], "not_exercised": ["focus and frontmost checks"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at b54ccb36: 1209 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py at b54ccb36, ports 9343/8781, screen locked: 308 PASS, 0 FAIL, 23 not exercised (lock-forced), exit 0; the #34 check passed with `page's tab opened=True` | pass | `r1-coder/integration.txt` |
| issue proof, red: on the tests commit 336af9ae (tab at 6 s, no popup exception) check_wait_popup failed in 3 of 3 runs, each with `page's tab opened=False` | pass | `r1-coder/red.txt` |
| issue proof, green: check_wait_popup passed in 10 of 10 runs, screen locked; run on 336af9ae with the fix's t_abx.py change uncommitted, which was then committed unedited as b54ccb36 | pass | `r1-coder/green.txt` |
| main-vs-branch regression run, check_wait_popup alternating: origin/main 53cfd545 passed 7 of 8 (its failing run has no ?popup=1 request, main-fail-headers.txt), the branch at b54ccb36 passed 8 of 8 | pass | `r1-coder/main-vs-branch.txt` |
| issue proof, cause: at 53cfd545 with the popup exception added before launch, a window.open 6 s after the click (activation false) opened in 3 of 3 runs and the #34 sequence passed | pass | `r1-coder/exp-6000-allow.txt` |
| issue proof, cause: at 53cfd545 without the exception, the same window.open was blocked (`opened: False`) in 3 of 3 runs and the #34 sequence failed | pass | `r1-coder/exp-6000-block.txt` |
| tests-untouched: `git diff 336af9ae -- abx/tests stealth-check/t_abx.py` changes the Preferences line (fix commit b54ccb36), and the tests commit changed 4 docstring lines of check_wait_popup; neither is ruled in DECISIONS.md yet (finding C149-1) | fail | `r1-coder/tests-diff.txt` |
| focus and frontmost checks | not-exercised | screen locked (screen-state.txt: com.apple.loginwindow before every run); 23 NOT-EXERCISED lines in integration.txt; the diff touches no launch or focus code |

Findings:
- **C149-1** (blocking) Changed test lines awaiting the verifier's ruling (Severity e). The fix commit changes the Preferences dict line to add `profile.content_settings.exceptions.popups` for BASE; the tests commit changed 4 docstring lines (4 s became 6 s, and the activation and popup-exception reason). The check's condition is unchanged; the tests commit added 2 lines (`opened`) and 1 detail line. — tests-diff.txt

Nits:
- **C149-2** The docstring says Chrome opens this tab as a popup window. In 4 solo runs on main 53cfd545 (3 passed) and 1 on the branch, Browser.getWindowForTarget gave the page and its tab the same windowId. The sentence predates this change, and main and the branch behave the same. — windows.txt
