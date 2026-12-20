# #280 A block page is a vendor's whole title, not a phrase anywhere in the title

Status: gatekeeper pass. Verifier r2 pass, reviewer r1 pass (2 nits), unit suite green after merging origin/main.
Merged under the merge rule (not at the loop cap).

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
  records the cost, the V1 narrowing and the deferral.
- Tests first (f5a8ad4c), plus one added test in the fix wave (66f9b6f3). Test lines are only added, plus the
  CONTRACT.md:51 spec row, changed twice and ruled accepted both times (`DECISIONS.md`, r1 and r2 verifier;
  `r1-gatekeeper/tests-untouched.txt`). No new CDP method, no new tell.

## Fix wave 1 (verifier V1, blocking, fixed)
The r1 suffix `Access denied(?: \|.*)?` with `re.I` handed off `Access Denied | Example Docs`, which main reads as
ordinary (`r1-verifier/e2e-main.txt` vs `r1-verifier/e2e-branch.txt`, docs row). The suffix now accepts only
Cloudflare's wording. The r2 verifier confirmed the docs page opens ok with mult 1.0, as on main
(`r2-verifier/e2e-branch.txt`, `r2-verifier/regression-e2e.txt`), and that the narrowed regex scales linearly on
1 MB titles (`r2-verifier/regex-cost.txt`).

## Proof it works (the issue's Done-when)
- Unit: the three ordinary titles from the issue and the two `Access denied | <site>` titles return None. `Access
  Denied`, `Access to this page has been denied.` and Cloudflare's 1020 title return a block page. The four titles the
  old test lists still match. Full suite 703 passed after merging origin/main (`r1-gatekeeper/rebased-tests.txt`).
- Integration at 4f0442ff (code identical to HEAD): check 186 opens a paced [::1] page with the Stack Overflow title.
  `abx open` exits 0 with `ok`, `abx snapshot` exits 0, the multiplier stays 1.0. Every existing challenge and 429
  check passes. 186 PASS, 0 FAIL (`r2-verifier/integration-rerun.txt`; the first r2 run's only FAIL was the known
  late-focus typing flake #209, `r2-verifier/integration.txt`).
- Main vs branch on the real CLI (throwaway Chrome, same probe on both trees, 15 local pages): the branch differs from
  main only where the issue asks and on the recorded tradeoffs below. Main does better on none
  (`r2-verifier/regression-e2e.txt`).

## Tradeoff (decided without the user, recorded in DECISIONS.md #280)
A site's own deny page whose title only contains a phrase (`Access denied - Example Shop`, `Access denied | Example
Shop`) no longer hands off. abx reads it as an ordinary page, as it already reads `403 Forbidden`. A bare
`Attention Required!` title (not a vendor's) hands off on main and not here. The vendor titles come from their stock
pages, as the issue says, not from a run against a real vendor.

## Unproven or not exercised
- Focus checks (5): the screen was locked in every integration run (`r2-verifier/screen-state.txt`:
  `com.apple.loginwindow`). The diff changes only `BLOCK_TITLES` and `detect_challenge`; no launch or focus code.
- The vendor titles are from their stock pages, not observed on a live vendor block.

## Deferred
- R1-N2 (nit): no unit row pins PerimeterX's title without its final `.`. Filed as #305.
- R1-N1 (nit): REPORT.md and the PR body showed the fix-wave ruling as pending. Fixed here and in the PR body.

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

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "05-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (5 in t_abx.py)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at HEAD 4f0442ff, clean tracked tree: 703 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at HEAD 4f0442ff: rerun 186 PASS, 0 FAIL, 5 not exercised (screen lock only), exit 0; #280 Stack Overflow check and every challenge/429 check pass. The first run's only FAIL was the #164 V1 late-focus typing check, the known flake #209 (its key window caught the previous command's keyup `('u','e','latefield')`), which passed on the rerun (integration.txt) | pass | `r2-verifier/integration-rerun.txt` |
| tests-untouched since tests commit f5a8ad4c, no merge commits: test_snapshot.py only gains the fix wave's new test; the one changed line is CONTRACT.md:51 (spec row narrowed per V1), ruled accepted in DECISIONS.md by this round | pass | `r2-verifier/tests-untouched.txt` |
| V1 re-check through the real CLI (throwaway Chrome on 9347, local [::1] pages): `Access Denied | Example Docs` opens and snapshots with exit 0 `ok`, mult 1.0, the same as main; `Access denied | Troubleshooting sign-in | Example Help Center` also exit 0, mult 1.0 (main hands it off) | pass | `r2-verifier/e2e-branch.txt` |
| issue's Done-when: the three ordinary titles return None; `Access Denied` and `Access to this page has been denied.` return a block page; the four old vendor titles still match (detect_challenge on the branch tree) and the e2e so/gh/jury pages exit 0 mult 1.0, akamai/px exit 3 mult 2.0 | pass | `r2-verifier/titles-branch.txt` |
| main-vs-branch regression run, same e2e_probe.py on git archive origin/main a36d9e70 and the branch: 15 pages; the branch differs from main only where the issue asks (so/gh/jury/help/shop no longer hand off; Akamai, PerimeterX, upper-case, padded, script-set and lower-case Cloudflare 1020 titles now hand off); cf, cf1020, `Attention Required! | Cloudflare` and docs match main. No page main handles better (shop is the recorded DECISIONS.md tradeoff, a site's own deny page, same shape as the help row) | pass | `r2-verifier/regression-e2e.txt` |
| fix wave's regex has no backtracking blow-up: detect_challenge on titles that enter the Cloudflare suffix branch and fail, 1 KB to 1 MB, scales linearly (1 MB: 0.45 ms and 1.5 ms min of 5) | pass | `r2-verifier/regex-cost.txt` |
| focus/frontmost checks (5 in t_abx.py) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before the unit/e2e run, the integration run and the rerun. The diff touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run t_abx.py (not rerun by the reviewer; the r2 verifier's rerun at 4f0442ff is 186 PASS 0 FAIL, and 8d084bc1 adds only evidence and a DECISIONS.md ruling)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at PR head 8d084bc1: 703 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched since tests commit f5a8ad4c, no merge commits: the only changed test line after it is CONTRACT.md:51 (ruled in DECISIONS.md by the r2 verifier); the tests commit's own changed line is CONTRACT.md:51 (ruled by the r1 verifier); test_snapshot.py and t_abx.py only gain lines | pass | `r1-review/tests-untouched.txt` |
| issue's proof: the three ordinary titles return None and Akamai/PerimeterX return a block page (unit, in the 703); t_abx check 186 opens the [::1] Stack Overflow-titled page with exit 0, mult 1.0, existing challenge checks pass (read in r2-verifier/integration-rerun.txt:154,545, not rerun here) | pass | `r1-review/unit.txt` |
| integration run t_abx.py (not rerun by the reviewer; the r2 verifier's rerun at 4f0442ff is 186 PASS 0 FAIL, and 8d084bc1 adds only evidence and a DECISIONS.md ruling) | not-exercised | reviewer role reads the diff; one integration lane at a time, and r2-verifier/integration-rerun.txt already covers this code |

### r1-gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "09-gate", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) on the final code"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict: r1-coder pass, r1-verifier fail (V1 blocking, fixed in rf1), rf1-coder pass, r2-verifier pass, r1-review pass (2 nits); no blocking finding and no failed check in the last verifier (r2) or last reviewer (r1) | pass | `r1-gatekeeper/gates.txt` |
| spot check: r2-verifier integration-rerun.txt check 186 (#280 Stack Overflow page, open exit 0, mult 1.0) PASS and SUMMARY 186 PASS 0 FAIL; regression-e2e.txt 15 pages, branch differs from main only on the issue's pages and the recorded tradeoffs; r1-review unit.txt 703 passed; the reviewer's head 8d084bc1 differs from HEAD only in evidence/ | pass | `r1-gatekeeper/spot-check.txt` |
| tests-untouched, whole branch: test_snapshot.py +23/-0, t_abx.py +38/-0; the only changed test line is CONTRACT.md:51 (tests commit and fix wave), both ruled accepted in DECISIONS.md; no merge commits | pass | `r1-gatekeeper/tests-untouched.txt` |
| unit suite after git merge origin/main (already up to date, merge base a36d9e70 = origin/main) at HEAD 8bb851a2, macOS: 703 passed, exit 0 | pass | `r1-gatekeeper/rebased-tests.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) on the final code | not-exercised | screen locked in every integration run (r2-verifier/screen-state.txt: com.apple.loginwindow). The diff changes only BLOCK_TITLES and detect_challenge in page.py; no launch or focus code. |
