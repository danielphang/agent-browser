# #276 A block page served with 429/503 gets its backoff hold and its logged status

Status: coder round 1. The verifier, reviewer and gatekeeper rounds update this file.

## What changed
- `abx/abx/cli.py` `Run.act`: `check_status(doc)` now runs before `check_challenge()` (two lines swapped, docstring
  order updated). `check_challenge` raises `Fail("challenge", 3)`, so before this a block page's HTTP status was never
  read. `check_status` never raises, and the challenge line is inserted at index 0, so the hand-off still comes first.
- A block page served with 429/503 (title `Just a moment...`, `Access denied | … Cloudflare …`) now gives exit 3 and
  the `challenge:` line as before, plus `backoff: HTTP 429 from <site>; the next act there waits 12xs`, a hold of
  2 min or more in `pacing.json` with `backoff {<site>: 1}`, and `status: 429` on the log row. Before: no backoff
  line, the next slot 1 to 8 s away, `status: null`.
- A block page with another status logs it (`status: 403`, `HTTP 403` line), so the log tells a 403 block from a 429.
- `DESIGN-abx.md` (429/503 bullet) and `skills/browser/SKILL.md` (backoff paragraph) say a block page's status counts.
  `DECISIONS.md` records the one side effect (below).
- Tests first (afd9036e, added lines only): three `cli.main` tests on a fake Chrome in
  `abx/tests/test_challenge_count.py`, and `stealth-check/t_abx.py` check 178 on a [::1] server answering 429 with a
  block title.
- No new CDP method, no new tell.

## Proof it works
- Unit, `r1-coder/unit.txt` (696 passed): `abx open` onto a 429 or 503 page titled `Just a moment...` exits 3, prints
  `error: challenge`, then the hand-off, then `backoff: HTTP <status> from shop.test`, leaves `backoff {shop.test: 1}`
  with the next slot at least 115 s away, and logs the status. A 403 block page logs 403. All three fail on main
  (`r1-coder/red.txt`).
- Main vs branch on the same fake pages (`r1-coder/proof-fake-main.txt`, `proof-fake-branch.txt`): the issue's
  `Access denied | shop.test used Cloudflare to restrict access` 429 gets `backoff: … waits 122s` and status 429 on
  the branch, and nothing (next slot 4 s, status null) on main. The plain `Too Many Requests` 429 is the same on both.
- Integration check 178 (`r1-coder/integration.txt:152`, `it/transcript.txt`): a [::1] 429 page titled
  `Just a moment...`, pacing on: exit 3, hand-off first, `backoff: HTTP 429 from ::1; the next act there waits 143s`,
  `backoff {'::1': 1}`, ::1 held 143 s after exit, log status 429. Full run 178 PASS, 0 FAIL, 5 not exercised.

## Unproven or not exercised
- Focus checks (5): the screen was locked (`r1-coder/screen-state.txt`). The diff touches no launch or focus code.
- Check 178 on main (main-vs-branch integration run): left to the verifier.
- That Cloudflare's rate-limit page (error 1015) is a 429 titled `Access denied | …` is the issue's report, not
  checked here; the fix covers any title `detect_challenge` matches.

## Decisions made without the user
- A block page with a status other than 429/503 now ends the domain's backoff streak, by DESIGN's rule "any other
  status resets n"; main left the streak alone only because it never read the status. `DECISIONS.md` (#276 entry)
  gives the one sequence where main holds longer (2 min vs 4 min) and how to undo.
- Check 178 runs under its own agent and ABX_HOME after the action-log check, as check_leave_guard does: ::1 is still
  held by the 429 check at that point, and the "it" agent's log stays as the action-log check counts it.

## Proposed follow-up (for the gatekeeper)
- An act whose `fn` raises after a navigation (`type` "nothing typed", `upload` "no file chooser opened", `select`
  "the page changed") also skips the status read. Not reproduced; from reading `abx/abx/cli.py`.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3)", "main-vs-branch integration run (t_abx.py check 178 on main)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit afd9036e with main's abx/abx; the 3 new tests fail for the bug itself (429 and 503 block pages print no `backoff:` line; the 403 block page prints no `HTTP 403` line: the status is never read); 693 others pass | pass | `r1-coder/red.txt` |
| unit suite with the fix (the diff in its header is HEAD 116d2c25's abx/abx change): 696 passed | pass | `r1-coder/unit.txt` |
| issue proof (unit): cli.main `open` onto a new document titled `Just a moment...` with status 429 and with 503 exits 3, line 1 `error: challenge`, line 2 the `challenge: block page` hand-off, prints `backoff: HTTP <status> from shop.test; the next act there waits`, pacing.json backoff == {shop.test: 1} with the next slot >= 115 s away, one log row with that status; a 403 block page logs status 403 and prints `HTTP 403` | pass | `r1-coder/unit.txt` |
| main vs branch on a fake Chrome (main: proof-fake-main.txt, branch: the evidence file), `abx open` through cli.main for 5 pages (429 `Too Many Requests` control; 429 `Just a moment...`; 429 `Access denied | ... Cloudflare ...`; 503 and 403 `Just a moment...`): main gives the block pages no backoff line, no backoff entry, next slot 1-8 s away and status null; the branch gives 429/503 block pages the backoff line under the hand-off, backoff {shop.test: 1}, next slot 122-126 s away, status logged; the control is the same on both | pass | `r1-coder/proof-fake-branch.txt` |
| integration t_abx.py (afd9036e plus the fix, identical to HEAD 116d2c25 per it-tree.txt): 178 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0 | pass | `r1-coder/integration.txt` |
| issue proof (integration, check 178): a [::1] server answering 429 with title `Just a moment...`, opened with pacing on under its own agent and ABX_HOME: exit 3, `challenge:` line first, `backoff: HTTP 429 from ::1; the next act there waits 143s`, pacing.json backoff {'::1': 1}, ::1 held 143 s after exit, log statuses [429] | pass | `r1-coder/it/transcript.txt` |
| tests-untouched: git diff afd9036e -- abx/tests stealth-check/t_abx.py is empty at HEAD 116d2c25; the tests commit adds 102 lines and removes none | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch integration run (t_abx.py check 178 on main) | not-exercised | left to the verifier; the coder ran the branch only. Main's behaviour on the same pages is in red.txt and proof-fake-main.txt. |
