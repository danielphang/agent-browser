# #280 A block page is a vendor's whole title, not a phrase anywhere in the title

Status: coder round 1 done (gate pass). Verifier, reviewer and gatekeeper rounds to follow.

## What changed
- `abx/abx/page.py` `detect_challenge`: `BLOCK_TITLES.fullmatch` with `re.I` against the vendors' whole titles
  (`Just a moment...`, `Attention Required! | Cloudflare`, `Access denied` alone or followed by ` | …`, `Access to this
  page has been denied` with or without its `.`, `Pardon Our Interruption`). Before, `BLOCK_TITLES.search` found
  `Access denied`, `Attention Required` and the others anywhere in the title, in one letter case only.
- An ordinary page whose title quotes an error (`mysql - Access denied for user ... - Stack Overflow`) now opens with
  `ok`, exit 0, and leaves the pacing multiplier at 1. Before: exit 3 and a hand-off on every look, multiplier 2.0.
- Akamai's `Access Denied` and PerimeterX's `Access to this page has been denied.` now hand off (exit 3). Before they
  read as ordinary pages.
- `DESIGN-abx.md` (Challenge / block detection) and `abx/tests/CONTRACT.md` state the rule. `DECISIONS.md` (#280)
  records the cost.
- Tests first (f5a8ad4c, test lines added only): three `detect_challenge` tests in `abx/tests/test_snapshot.py`, and
  `stealth-check/t_abx.py` check 186. No new CDP method, no new tell.

## Proof it works (the issue's Done-when)
- Unit: the three ordinary titles from the issue return None; `Access Denied` and `Access to this page has been
  denied.` return a block page; the four titles the old test lists still match. The new tests fail on main's code
  (`r1-coder/red.txt`) and pass on the branch (`r1-coder/unit.txt`, 702 passed; `r1-coder/unit-new.txt`).
- Integration check 186: a paced [::1] page with the Stack Overflow title, own agent and ABX_HOME: `abx open` exits 0
  with `ok`, `abx snapshot` exits 0, mult 1.0. The existing challenge checks (31, 32, 115, 116, 178) still pass. Full
  run 186 PASS, 0 FAIL (`r1-coder/integration.txt`).
- Main vs branch through the real CLI on a throwaway Chrome, same script (`r1-coder/proof_e2e.py`): main hands off
  the Stack Overflow, GitHub and jury pages (exit 3, mult 2.0) and reads Akamai and PerimeterX as ordinary; the branch
  does the reverse; `Just a moment...` hands off on both (`r1-coder/e2e-main.txt`, `r1-coder/e2e-branch.txt`).

## Tradeoff
A site's own deny page whose title only contains a phrase (`Access denied - Example Shop`) no longer hands off. abx
reads it as an ordinary page, as it already reads `403 Forbidden`. The vendor titles come from their stock pages, as
the issue says, not from a run against a real vendor.

## Unproven or not exercised
- Focus checks (5): the screen was locked (`r1-coder/screen-state.txt`: `com.apple.loginwindow`). The diff touches no
  launch or focus code.
- A full t_abx.py run on main's code (left to the verifier). The real-CLI comparison above covers the changed pages.

## Checks
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3)", "main-vs-branch full integration run (t_abx.py on main's abx)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit f5a8ad4c with main's abx/abx (diff --stat empty); the two new tests fail for the bug itself (the Stack Overflow title returns a block page; `Access Denied` returns None); 700 others pass | pass | `r1-coder/red.txt` |
| unit suite at HEAD 3e2f57d5 (clean tree): 702 passed | pass | `r1-coder/unit.txt` |
| issue proof (unit): the three ordinary titles from the issue return None; `Access Denied` and `Access to this page has been denied.` return a block page; the four titles test_block_page_titles lists still match; Cloudflare's `Access denied` title with its site suffix still matches | pass | `r1-coder/unit-new.txt` |
| detect_challenge on every title from the issue, main vs branch: main flags the 3 ordinary titles and misses Akamai and PerimeterX (with and without the period); the branch inverts exactly those; the 5 vendor titles main matched and the unrelated title are unchanged | pass | `r1-coder/titles-branch.txt` |
| integration t_abx.py at HEAD 3e2f57d5 (clean tree): 186 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0 | pass | `r1-coder/integration.txt` |
| issue proof (integration, check 186): a paced [::1] page titled `mysql - Access denied for user 'root'@'localhost' (using password: YES) - Stack Overflow`, own agent and ABX_HOME: open exit 0 `ok`, snapshot exit 0, mult 1.0 | pass | `r1-coder/integration.txt` |
| existing challenge checks still pass in that run: 31 (block page exit 3 + hand-off), 32 (multiplier 2.0 + screenshot), 115 and 116 (#166 counting), 178 (#276 429 block page) | pass | `r1-coder/integration.txt` |
| main vs branch, real CLI on a throwaway Chrome (port 9341, scratch profile), local [::1] pages served 200, pacing on, own agent and home per page: main hands off the Stack Overflow, GitHub and jury pages on open and snapshot (exit 3, mult 2.0) and reads Akamai and PerimeterX as ordinary (exit 0, mult 1.0); the branch gives the reverse; `Just a moment...` hands off on both (main: e2e-main.txt) | pass | `r1-coder/e2e-branch.txt` |
| tests-untouched: git diff f5a8ad4c -- abx/tests stealth-check/t_abx.py is empty at HEAD; the tests commit adds 18 lines to test_snapshot.py and 38 to t_abx.py, removes none, and changes one CONTRACT.md doc row | pass | `r1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
| main-vs-branch full integration run (t_abx.py on main's abx) | not-exercised | left to the verifier; the coder ran t_abx.py on the branch only. Main's behaviour on the same pages through the real CLI is in e2e-main.txt. |
