# #280 A block page is a vendor's whole title, not a phrase anywhere in the title

Status: coder fix wave 1 done (gate pass) after verifier round 1 found V1. Re-verify, reviewer and gatekeeper to follow.

## What changed
- `abx/abx/page.py` `detect_challenge`: `BLOCK_TITLES.fullmatch` with `re.I` against the vendors' whole titles:
  `Just a moment...`, `Attention Required! | Cloudflare`, `Access denied` alone or as `Access denied | <site> used
  Cloudflare to restrict access`, `Access to this page has been denied` with or without its `.`, and
  `Pardon Our Interruption`. Before, `BLOCK_TITLES.search` found `Access denied`, `Attention Required` and the others
  anywhere in the title, in one letter case only.
- An ordinary page whose title quotes an error (`mysql - Access denied for user ... - Stack Overflow`) or names the
  error then its site (`Access Denied | Example Docs`) opens with `ok`, exit 0, and leaves the pacing multiplier at 1.
- Akamai's `Access Denied` and PerimeterX's `Access to this page has been denied.` now hand off (exit 3). Before they
  read as ordinary pages.
- `DESIGN-abx.md` (Challenge / block detection) and `abx/tests/CONTRACT.md` state the rule. `DECISIONS.md` (#280)
  records the cost and the V1 narrowing.
- Tests first (f5a8ad4c), plus one added test in the fix wave (66f9b6f3). Test lines are only added, plus the one
  CONTRACT.md:51 spec row. No new CDP method, no new tell.

## Fix wave 1 (verifier V1, blocking)
The r1 suffix `Access denied(?: \|.*)?` with `re.I` handed off `Access Denied | Example Docs`, which main reads as
ordinary (`r1-verifier/e2e-main.txt` vs `r1-verifier/e2e-branch.txt`, docs row). Reproduced at the start of the fix
wave (`rf1-coder/v1-repro-titles.txt`, `rf1-coder/v1-repro-e2e-before.txt`). The suffix now accepts only Cloudflare's
wording. The docs page opens ok with mult 1.0 on the branch, as on main (`rf1-coder/e2e-after.txt`,
`rf1-coder/regression-e2e.txt`).

## Proof it works (the issue's Done-when)
- Unit: the three ordinary titles from the issue and the two `Access denied | <site>` titles return None. `Access
  Denied`, `Access to this page has been denied.` and Cloudflare's 1020 title return a block page. The four titles the
  old test lists still match (`rf1-coder/unit-new.txt`; full suite 703 passed, `rf1-coder/unit.txt`).
- Integration: a paced [::1] page with the Stack Overflow title, with its own agent and ABX_HOME. `abx open` exits 0
  with `ok`, `abx snapshot` exits 0, and the multiplier stays 1.0. Every existing challenge and 429 check still passes.
  Full run 186 PASS, 0 FAIL (`rf1-coder/integration.txt`).
- Main vs branch on the real CLI (throwaway Chrome, same probe script): the branch differs from main only where the
  issue asks. so/gh/jury no longer hand off. Akamai, PerimeterX, upper-case, padded and script-set vendor titles now
  hand off. `Just a moment...`, Cloudflare 1020 and the docs page match main (`rf1-coder/regression-e2e.txt`).

## Tradeoff
A site's own deny page whose title only contains a phrase (`Access denied - Example Shop`, `Access denied | Example
Shop`) no longer hands off. abx reads it as an ordinary page, as it already reads `403 Forbidden`. A bare
`Attention Required!` title (not a vendor's) hands off on main and not here. The vendor titles come from their stock
pages, as the issue says, not from a run against a real vendor.

## Unproven or not exercised
- Focus checks (5): the screen was locked in every run (`rf1-coder/screen-state.txt`: `com.apple.loginwindow`). The
  diff touches no launch or focus code.
- CONTRACT.md:51 was changed again in the fix wave (narrowed per V1). It awaits this round's verifier ruling in
  `DECISIONS.md`.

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

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "05-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (5 in t_abx.py)"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch (702 passed) | pass | `r1-verifier/unit.txt` |
| integration run t_abx.py (rerun: 186 PASS, 0 FAIL, 5 not exercised; first run's only FAIL was the #34 wait-popup check, known flake #149, which passed on the rerun) | pass | `r1-verifier/integration-rerun.txt` |
| tests-untouched diff: no test line changed after tests commit f5a8ad4c, no merges; the tests commit's one changed line (CONTRACT.md:51) ruled in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| issue's Done-when: the three ordinary titles return None, Access Denied and Access to this page has been denied. return a block page (unit rows and titles-branch.txt); t_abx check 186 opens the [::1] Stack Overflow-titled page with exit 0, mult 1; existing challenge and 429 checks all pass | pass | `r1-verifier/integration-rerun.txt` |
| issue's Done-when end to end on the real CLI: so/gh/jury pages exit 0 mult 1.0, akamai/px/cf pages exit 3 mult 2.0 on the branch | pass | `r1-verifier/e2e-branch.txt` |
| main-vs-branch regression run of the issue's reproduction (same script on both trees; main hands off so/gh/jury and misses akamai/px; branch does the reverse; cf hands off on both) | pass | `r1-verifier/e2e-main.txt` |
| focus/frontmost checks (5 in t_abx.py) | not-exercised | screen-state.txt: frontmost is com.apple.loginwindow (screen locked) before every run |

Findings:
- **V1** (blocking) Severity (a): main does better than the branch on the same reproduction. An ordinary page titled `Access Denied | Example Docs` (a help or docs page about the error, site name after a pipe, the user-impact class the issue names) opens ok on main (exit 0, mult 1.0) but is handed off on the branch (open and snapshot exit 3, mult 2.0). The new re.I flag plus the open ` | .*` suffix turns main's case-sensitive miss into a false hand-off. The same suffix also keeps handing off `Access denied | Troubleshooting sign-in | Example Help Center` (both trees). — e2e-main.txt (docs: open exit=0, mult=1.0) vs e2e-branch.txt (docs: open exit=3 'error: challenge', mult=2.0); titles-main.txt / titles-branch.txt rows hunt:site-suffix

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 reproduced before the fix: detect_challenge on the docs title (Access Denied, pipe, Example Docs) is None on main a36d9e70 and a block page on the r1 branch c2fc5eb6; real CLI on the r1 branch: docs page open and snapshot exit 3, mult 2.0 | pass | `rf1-coder/v1-repro-e2e-before.txt` |
| red: the new test (the docs title and the help-center title, each Access denied then a pipe then the site, return None) fails against the r1 regex for the bug itself; the 5 other challenge-title tests pass | pass | `rf1-coder/red.txt` |
| unit suite at HEAD cc623e20 (clean tracked tree): 703 passed | pass | `rf1-coder/unit.txt` |
| issue proof (unit): the 6 challenge-title tests pass, the issue's three ordinary titles and the two site-suffix titles return None, the vendor titles (Akamai, PerimeterX, Cloudflare 1020 suffix, the four old titles) return a block page | pass | `rf1-coder/unit-new.txt` |
| V1 fixed through the real CLI (throwaway Chrome on 9343, local [::1] pages): docs page open and snapshot exit 0 `ok`, mult 1.0; the other 10 pages give the same result as before the fix | pass | `rf1-coder/e2e-after.txt` |
| main-vs-branch regression run, same e2e_probe.py: the branch differs from main only where the issue asks (so/gh/jury no longer hand off; Akamai, PerimeterX, upper-case, padded and script-set vendor titles now hand off); cf, cf1020 and docs match main | pass | `rf1-coder/regression-e2e.txt` |
| detect_challenge over every issue and hunt title, main vs branch: rf1 changes only the two site-suffix rows from r1 (both now None); vs main the branch differs only in the issue's rows, letter case, the optional PerimeterX period, the help-center row and bare `Attention Required!` | pass | `rf1-coder/titles-branch.txt` |
| integration t_abx.py at HEAD cc623e20: 186 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0; #280 Stack Overflow check and every challenge/429 check pass | pass | `rf1-coder/integration.txt` |
| tests-untouched since tests commit f5a8ad4c, no merges: test_snapshot.py gains 5 lines and loses none; one changed line, CONTRACT.md:51 (spec text narrowed per V1, as the r1 ruling foresaw), is for this round's verifier to rule in DECISIONS.md | pass | `rf1-coder/tests-untouched.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow before the e2e and integration runs; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
