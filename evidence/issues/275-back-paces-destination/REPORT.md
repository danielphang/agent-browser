# #275 `abx back` paces on the page it loads

Status: coder round 1. The verifier, reviewer and gatekeeper rounds add their sections below.

## What changed
- `abx/abx/cli.py` `cmd_back`: it already read the history entry it loads; it now passes that entry's domain to
  `act()` (`pace.domain_of(prev["url"])`), as `cmd_open` passes its URL's. Before, `act()` read the current page, so
  `back` paced, capped and backed off on the page it leaves.
- Effect after a 429/503 hold: `back` out of the held site loads the other page at once and leaves the hold as it
  was; `back` into the held site waits out the hold or, past `ABX_MAX_WAIT`, is refused with nothing sent; a 429 met
  on the way back holds only the site loaded, no longer the one left.
- `DESIGN-abx.md` Pacing names the rule. `skills/browser/SKILL.md` gets one sentence: `back` counts on the site it
  goes back to.
- Tests first (commit 9b1e7a94, added lines only): two `cli.main` tests on a fake Chrome in
  `abx/tests/test_paced_refusal.py`, and `stealth-check/t_abx.py` check 177 inside the [::1] 429 check.
- No new CDP method, no new tell; the gap kind (`act`, median 2.5 s) is unchanged.

## Proof it works
- Unit (a), `r1-coder/proof-unit.txt`: `back` from example.com (held 1 h) to example.org prints `ok` and the
  example.org url line, sends `Page.navigateToHistoryEntry`, never sleeps, and keeps example.com's hold and streak.
  On main it printed `error: paced: next act on example.com allowed in 3600s …` (`r1-coder/red.txt`).
- Unit (b): `back` into held example.com exits 1 with `error: paced: next act on example.com allowed in 3600s
  (backoff after HTTP 429/503); not waiting`, sends no history navigation, leaves pacing.json byte-identical. On main
  it exited 0 after navigating into the hold (`r1-coder/red.txt`).
- Integration check 177 (`r1-coder/it/transcript.txt`): during the 429 hold, `abx open` a 127.0.0.1 page then
  `abx back` prints `error: paced: next act on ::1 allowed in 136s (backoff after HTTP 429/503); not waiting`, and
  the 429 server's hits stay `['/first']`. Full run: 177 PASS, 0 FAIL, 5 not exercised (`r1-coder/integration.txt`).

## Unproven or not exercised
- Focus checks: the screen was locked (`r1-coder/screen-state.txt`). The diff touches no launch or focus code.
- Check 177 on main (the main-vs-branch run) is left to the verifier.

## Out of scope (proposed follow-up)
- A link `click` that lands on another site has the same root: `act()` paces on the page the click starts on, so a
  cross-site link into a held site is not paced there. Its destination is not known before the click.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)", "main-vs-branch regression run (integration check 177 on main)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 9b1e7a94 with main's cli.py; both new tests fail for the bug itself: (a) back out of example.com prints `error: paced: next act on example.com allowed in 3600s` (paced on the page it leaves), (b) back into held example.com exits 0 (navigated into the hold); 691 others pass | pass | `r1-coder/red.txt` |
| unit suite at HEAD f16916b8: 693 passed | pass | `r1-coder/unit.txt` |
| issue proof (unit a): `back` from example.com, held 1 h, to example.org exits 0 with `ok` and `url=https://example.org/ title=Page`, sends Page.navigateToHistoryEntry, never sleeps (Pacer.sleep raises), keeps example.com's next slot and backoff streak 5 | pass | `r1-coder/proof-unit.txt` |
| issue proof (unit b): `back` into example.com, held 1 h (over the default ABX_MAX_WAIT 540 s), exits 1 with `error: paced: next act on example.com allowed in 3600s (backoff after HTTP 429/503); not waiting`, sends no Page.navigateToHistoryEntry, pacing.json byte-identical | pass | `r1-coder/proof-unit.txt` |
| integration t_abx.py at f16916b8: 177 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0 | pass | `r1-coder/integration.txt` |
| issue proof (integration, check 177): during the [::1] 429 hold, `abx open` 127.0.0.1/index.html then `abx back` (pacing on, ABX_MAX_WAIT=5) exits 1 with `error: paced: next act on ::1 allowed in 136s (backoff after HTTP 429/503); not waiting`; the 429 server's hits stay ['/first'] | pass | `r1-coder/it/transcript.txt` |
| tests-untouched: git diff 9b1e7a94 -- abx/tests stealth-check/t_abx.py is empty; the tests commit itself adds 82 lines and removes none | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch regression run (integration check 177 on main) | not-exercised | left to the verifier; the coder ran the branch only. Main's unit behaviour is in red.txt. |
