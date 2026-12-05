# #175 A normal status ends a 429'd site's backoff streak only when that site may have answered

Status at 8d1cd00: coder round 1, verifier rounds 1-3 (V1 and V2 blocking, then fixed; r3 pass), fix waves rf1 and
rf2, review round 1 (RV1 should-fix, fixed in rvf1, re-checked pass by rvf1-verifier) and review round 2
(pass-with-fixes) are done. The code is unchanged since the r3-verified head 6df3e51.

**Gatekeeper outcome: left open for one fix wave, PR stays ready for review.** No blocking finding and no failed
check is open, and every changed test line is ruled (`gatekeeper/tests-untouched.txt`). Review round 2's should-fix
RW1 is open and the review loop is below its cap, so the merge rule sends it to a fix wave before any merge
(`gatekeeper/spot-check.txt`, `gates.txt`). Merging origin/main b4c1679 still conflicts only in DECISIONS.md, where both
sides append (`gatekeeper/merge-check.txt`); the next coder resolves it with `git merge origin/main`.

Next wave (fresh coder, then the narrowed re-verify and one reviewer round):
- **RW1** (should-fix): a `back` from b's 429 page to a page with no hostname (about:blank, file://; status 0) still
  ends b's streak, because `check_status` falls back to the paced domain (`abx/abx/cli.py:353`) and
  `Pacer.response` pops `landed_domain or domain` (`abx/abx/pace.py:141`). Main does the same
  (`r2-review/hostless-back-main.txt` vs `hostless-back-branch.txt`). #145 says `back` after the first `open` does
  land on about:blank, so the path is reachable. Suggested fix: treat status 0 as no answer before the reset, plus a
  `test_status.py` case that keeps `{'twitter.test': 1}`.
- **RW2/RW3** (nits): one boolean in place of `kind` and `start_status`; DESIGN-abx.md bullet wording; the first #175
  DECISIONS.md heading states the superseded rule; the r3 ruling credits the CONTRACT.md row change to d0a573a, which
  09e6919 made (the ruling's content matches that row).

## What changed

- `abx/abx/pace.py` `Pacer.response(domain, status, landed_domain, kind="act", start_status=0)`: on a status other
  than 429/503 it ends the streak of the landed domain (`landed_domain or domain`). It ends the paced `domain`'s
  streak too, unless the act was a `back` or click from a page `domain` gave no normal answer on (`start_status` 0,
  429 or 503). An `open` always ends it: it asked `domain`, which answered with the page or a redirect (V1). After a
  429, the tab sits on the error page, and a `back` from there to a.com leaves the 429 site's streak running (#175).
  A click from a normal page (a results list whose links open new tabs) ends the list site's streak, as main does
  (V2). Which domains a 429/503 holds and escalates is unchanged (both, #13 R2-1).
- `abx/abx/cli.py`: `Run.act` keeps the start page's status from its existing `DOC_JS` read and passes it, with its
  kind, through `check_status` to `Pacer.response`. No new CDP call.
- `DESIGN-abx.md` (429/503 bullet) and `abx/tests/CONTRACT.md` (`Pacer.response` row) describe the method as it
  behaves. `DECISIONS.md` records the rule, both fix waves and why the `open` clause stays.
- Tests: 093d37a adds the Done-when cases to `test_pace.py` and changes the `Pacer.response` row of
  `abx/tests/CONTRACT.md`. 0b7ce24 adds lines only. Fix commit 3d9856d and tests commit 09e6919 change that row again
  (`kind`, then `start_status`). 09e6919 also gives the `Run.act` test in `test_status.py` a start-status column, adds
  two cases for an act from the paced domain's own 429 page, and flips its `click-lands-elsewhere` case to expect the
  streak to end (the old expectation pinned V2). The r1, r2 and r3 verifiers ruled each changed line accepted
  (DECISIONS.md, the three "Ruling" entries for #175).

## Proof

Real abx runs drive a throwaway Chrome against local sites (a.localhost, x.localhost, r.localhost and `[::1]` as the
429 site) with pacing on, at 6df3e51 against origin/main b4c1679. Fake-clock and unit runs are at d3a19d4; the code is
the same.

| claim | main (b4c1679) | branch (code at d0a573a) | evidence |
|---|---|---|---|
| Done-when, real abx: 429 on b, `back` to a (200), b's next 429 waits 240-288 s (click / open paths) | 139 s / 143 s, streak `{}` after the back (fail) | 272 s / 269 s, `{'::1': 1}` kept | `r3-verifier/e2e-main.txt`, `r3-verifier/e2e-branch.txt` |
| Done-when, unit: FakeTime Done-when cases, landed-domain, open and click resets, same-domain reset, the four `Run.act` cases | | 10 passed | `rvf1-coder/donewhen-tests.txt` |
| Done-when, fake clock (click / open paths) | 130 s / 138 s (fail) | 252 s / 276 s | `rvf1-coder/flows.txt` |
| V1, real abx: `open` of a site that redirects to the 429 site, 429 then 200 then 429; the third waits 120-144 s | 131 s | 128 s | `r3-verifier/redirect-main.txt`, `r3-verifier/redirect-branch.txt` |
| V2, real abx: a results list that opens each result in a new tab, 429 then 200 then 429; the list site's streak ends at the 200 and the third waits 120-144 s | 139 s | 137 s (252 s and `{'x.localhost': 2}` before rf2) | `r3-verifier/newtab-main.txt`, `r3-verifier/newtab-branch.txt`, `r2-verifier/newtab-branch.txt` |
| V1 and V2, fake clock: seven 429/200 cycles each | 140, 130, 132, 139, 134, 142, 138 s | identical | `rvf1-coder/flows.txt` |
| mutants of the rule (rf1's rule, no `open` clause, 0 as normal, 429 as normal, main's rule, status not passed x2) | | 7 of 7 killed | `r3-verifier/mutants.txt` |
| full unit suite at d3a19d4 | | 506 passed | `rvf1-coder/unit.txt` |

## Unproven / not-exercised

- `stealth-check/t_abx.py` was not run: lane A owns its ports. Pacing and backoff skip localhost and 127.0.0.1, so
  the local probe cannot reach this code. The diff adds no CDP call and touches no launch or focus code. The screen
  was locked during the verifier runs (`r3-verifier/screen-state.txt`), so no focus check was exercised.
- RW1's real-Chrome path (back to about:blank) is reproduced only through `Run.act` with a fake CDP
  (`r2-review/hostless_back.py`).
- The merge with origin/main and a post-merge unit run (`rebased-tests.txt`) have not been done; they belong to the
  merge step after the RW1 wave.

## Filed from this issue

- #195: the `backoff:` line names the landed domain but prints the longest wait of both held domains (found by the r2
  verifier; main has the same shape).

## Decisions made without you

- The `open` clause stays, although the r2 verifier suggested dropping it. With the start page's status alone, an
  `open` that leaves the landing site's 429 page brings V1's growth back (`r3-verifier/mutants.txt`, M2).
- A `back` or click from a page with no HTTP status (Chrome's page for a load with no response, or an unreadable
  timing entry) keeps the paced domain's streak, as from a 429 page. That errs toward waiting longer, the direction
  TELLS D12 accepts (DECISIONS.md, "A normal status ends the act's own domain's streak unless the act left that
  domain's error page").

## Gates

Every verdict through `gate.py`: `gates.txt`. Tables below are `report.py` output.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-175-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run: both cases of test_a_normal_status_on_another_domain_keeps_the_streak fail on main's pace.py for the right reason (b.com's second 429 waits 138.2 s / 130.1 s, the first-429 range, instead of 240-288 s); the paired test_a_normal_status_ends_the_landed_domains_streak passes on main by design | pass | `r1-coder/red.txt` |
| unit suite green at e3f55bf (500 passed) | pass | `r1-coder/unit.txt` |
| tests-untouched: no line under abx/tests or t_abx.py changed after tests commit 093d37a (empty diff); the tests commit itself changes one CONTRACT.md row (Pacer.response) for the r1 verifier to rule (tests-commit.txt) | pass | `r1-coder/test-diff.txt` |
| issue proof: 429 on b.com, response('b.com', 200, 'a.com'), another 429 on b.com waits 240-288 s (open and click cases); the landed domain's own streak still ends; existing test_normal_response_resets_backoff passes unchanged | pass | `r1-coder/proof.txt` |
| main-vs-branch regression run, fake-clock repro.py (the issue's two paths, seed 0): main 140.3 s then 138.2 s / 130.1 s with backoff {} after the back (repro-main.txt, exit 1); branch 140.3 s then 276.4 s / 252.4 s with {'b.com': 1} kept (exit 0) | pass | `r1-coder/repro-branch.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the brief reserves t_abx.py for lane A (fixed ports); unit tests only. Pacing and backoff skip localhost/127.0.0.1 (pace_skipped), so the local probe cannot reach Pacer.response's streak logic; pace.py makes no CDP calls and the diff touches no launch, focus or browser code, so no screen-state was recorded. |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-175-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 549f55e, re-run by the verifier (500 passed, exit 0) | pass | `r1-verifier/unit.txt` |
| tests-untouched: nothing under abx/tests or t_abx.py changed after tests commit 093d37a, no merge commits; the tests commit's one changed line (CONTRACT.md Pacer.response row) is ruled accepted in DECISIONS.md | pass | `r1-verifier/tests-untouched.txt` |
| issue proof, end to end with real abx commands on a throwaway Chrome (CDP 9351), local sites a.localhost and [::1], pacing on: click path (click a->b 429, back, click) b's second 429 waits 262 s, open path (open b 429 empty body, back, open b) 267 s, both in 240-288 s with ::1 held >= 261 s; plus the Done-when unit test red on main's pace.py (red-main.txt: 138.2 s / 130.1 s) and every mutant of the fix line killed (mutants.txt) | pass | `r1-verifier/e2e-branch.txt` |
| main-vs-branch regression run, same e2e reproduction on main 8027dd3 (CDP 9352): main 128 s / 120 s with backoff {} after back (FAIL), branch 262 s / 267 s with {'::1': 1} kept; b-server saw no request earlier on the branch than on main | pass | `r1-verifier/e2e-main.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the kickoff reserves t_abx.py for lane A (fixed ports 9335/8771). The diff touches only pace.py (no CDP, launch or focus code); the e2e runs above drove real abx on their own ports. Screen was locked (screen-state.txt, screen-state-e2e.txt: com.apple.loginwindow), so no focus check could have been exercised either. |

Findings:
- **V1** (blocking) An `abx open` of a site that redirects to another site (twitter.com -> x.com, an SSO or shortener hop) is paced on the opened domain, and a 429 at the landing site holds and escalates both. On the branch, the landing site's later 200 ends only the landed domain's streak, so the opened domain's streak never ends while every open of it redirects: each later, non-consecutive 429 waits twice the last, up to the 30-min cap (+20 %), persisted across sessions. The opened domain did answer (with the redirect), so by the issue's own rule ('clear the streak of the domain that answered') it should end. Main resets it and waits 120-144 s each time. Real abx, local only: open r.localhost (302 -> [::1] 429), open r.localhost (302 -> 200), open r.localhost (302 -> 429): main third wait 139 s, streak {} after the 200; branch 275 s, streak {'r.localhost': 1} after the 200 and 2 after. Fake clock, seven 429/200 cycles: main 140,130,132,139,134,142,138 s; branch 140,260,529,1110,1972,2127,1901 s with {'twitter.com': 7}. DECISIONS.md's #175 residual says only that the next 429 'waits the doubled time'; the raw runs show it compounds to the cap and never resets. — redirect-main.txt vs redirect-branch.txt (e2e_redirect.py, real abx, CDP 9354/9353); redirect-growth.txt (redirect_growth.py)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-175-coder", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["ruling for the one changed test line since 093d37a: the abx/tests/CONTRACT.md Pacer.response row (kind argument, open clause) in fix commit 3d9856d", "real-abx rerun of r1-verifier/e2e_redirect.py (open r.localhost redirecting to [::1], 429/200/429) on the branch", "integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run at e3c713c (before the fix): the new cli-level test_a_200_ends_the_streak_of_each_domain_that_answered[open-redirects] fails on the V1 state itself (backoff {'twitter.test': 1} left after the open's 200, expected {}); the new pace-level test fails on the missing kind argument; the paired [click-lands-elsewhere] case passes, pinning #175 at the cli level | pass | `rf1-coder/red.txt` |
| unit suite at 3d9856d (503 passed, exit 0) | pass | `rf1-coder/unit.txt` |
| tests diff since tests commit 093d37a: test_pace.py +11/-0 and test_status.py +36/-0, all in this wave's tests commit 0b7ce24 (added lines only); no merge commits; stealth-check/t_abx.py untouched | pass | `rf1-coder/test-diff.txt` |
| ruling for the one changed test line since 093d37a: the abx/tests/CONTRACT.md Pacer.response row (kind argument, open clause) in fix commit 3d9856d | not-exercised | The coder does not rule: this round's verifier rules it in DECISIONS.md (entry 'An `open` also ends the opened domain's backoff streak', which names the line). Diff in test-diff.txt. |
| issue proof: #175 Done-when still holds after the fix wave (fake-clock repro, b.com's second 429 after the back waits 276.4 s open path / 252.4 s click path, in 240-288 s); V1 tests green; 4 of 4 mutants of the fix killed (no open clause, kind not passed, always open, every act as open) | pass | `rf1-coder/proof-175.txt` |
| main-vs-branch regression run on V1's reproduction, fake clock, seed 0, seven open-redirect 429/200 cycles as `abx open` now calls Pacer.response: branch 140,130,132,139,134,142,138 s with backoff {} after, identical to main 8027dd3 in r1-verifier/redirect-growth.txt (before the fix wave the branch waited 140,260,529,1110,1972,2127,1901 s, repro-before.txt) | pass | `rf1-coder/repro-after-open.txt` |
| real-abx rerun of r1-verifier/e2e_redirect.py (open r.localhost redirecting to [::1], 429/200/429) on the branch | not-exercised | Not run: the kickoff limits this coder to unit tests. The cli-level test drives the real Run.act and check_status against a fake Chrome; the r2 verifier owns the real-abx rerun. |
| integration stealth-check/t_abx.py | not-exercised | Not run: the kickoff reserves t_abx.py for lane A (fixed ports); unit tests only. Pacing skips localhost/127.0.0.1, so the probe cannot reach Pacer.response; the diff adds no CDP call and touches no launch, focus or browser code, so no screen-state was recorded. |

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "issue-175-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at ba193f1, re-run by the verifier (503 passed, exit 0) | pass | `r2-verifier/unit.txt` |
| tests-untouched since tests commit 093d37a: no merge commits; test_pace.py +11/-0 and test_status.py +36/-0 (added only); t_abx.py untouched; the one changed line (abx/tests/CONTRACT.md Pacer.response row, fix commit 3d9856d) is ruled accepted in DECISIONS.md ('Ruling: the Pacer.response row of abx/tests/CONTRACT.md, again') | pass | `r2-verifier/tests-untouched.txt` |
| issue proof at ba193f1, end to end with real abx on a throwaway Chrome (CDP 9363), local a.localhost and [::1], pacing on: click path b's second 429 after back waits 275 s, open path 259 s, both in 240-288 s, ::1 held 275.0 s / 259.1 s; V1 fixed with real abx (r1-verifier/e2e_redirect.py: third redirected open waits 142 s, in 120-144 s, redirect-branch.txt); 5 of 5 mutants of the fix wave killed by the unit tests (mutants.txt) | pass | `r2-verifier/e2e-branch.txt` |
| main-vs-branch regression run, same scripts on main 8027dd3 (git-archive copy): issue repro main 138 s / 132 s (FAIL, streak {} after back) vs branch 275 s / 259 s; V1 redirect repro main 141 s vs branch 142 s (both PASS, branch no longer worse); fake clock seven V1 cycles identical on main and branch (growth.txt). The new-tab reproduction where main does better is finding V2, not this check | pass | `r2-verifier/e2e-main.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the kickoff reserves t_abx.py for lane A (fixed ports). The fix wave touches pace.py and one argument in cli.py, no CDP, launch or focus code. Screen locked (screen-state.txt: com.apple.loginwindow), so no focus check could have been exercised. |

Findings:
- **V2** (blocking) V1's defect class survives for a click. A results list whose links open in a new tab, worked as skills/browser/SKILL.md documents (click a result, `abx back` closes the tab without an act, click the next): each click is paced on the list site, a result's 429 holds and escalates the list site too (#13 R2-1), and on the branch a later result's 200 ends only the result site's streak. The list site never lands again, so its streak never ends and every non-consecutive 429 from any result doubles its hold, up to the 30-min cap. The fix wave's DECISIONS.md residual says the streak 'ends at that domain's next landed normal status'; in this flow that status never comes. Real abx, local only: open x.localhost list; click r1 (new tab, 429), back, click r2 (new tab, 200), back, click r3 (new tab, 429): branch third wait 252 s with backoff {'x.localhost': 2}; main 126 s with backoff {} after the 200. Fake clock, seven 429/200 cycles from different result sites: main 140,130,132,139,134,142,138 s; branch 140,260,529,1110,1972,2127,1901 s with {'list.com': 7}. — newtab-branch.txt vs newtab-main.txt (e2e_newtab.py, real abx, CDP 9365/9366); growth.txt (newtab_growth.py)

### rf2-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-175-coder", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["tests diff of this wave (d818c39..HEAD; no merge commits since 093d37a): test_pace.py +11/-0; test_status.py +10/-6 and the CONTRACT.md Pacer.response row changed, named in DECISIONS.md for the next verifier to rule", "real-abx rerun of r2-verifier/e2e_newtab.py, r1-verifier/e2e.py and e2e_redirect.py on the fix", "integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run on the unfixed code d818c39 with this wave's tests (09e6919): test_a_200_ends_the_streak_of_each_domain_that_answered[click-lands-elsewhere] fails on V2's state itself (backoff {'twitter.test': 1} left after a click from twitter.test's 200 page landed on x.test with 200, expected {}); the new pace-level test fails on the missing start_status argument; the two new 429-start cases pass on the unfixed code | pass | `rf2-coder/red.txt` |
| unit suite at d0a573a (506 passed, exit 0) | pass | `rf2-coder/unit.txt` |
| tests diff of this wave (d818c39..HEAD; no merge commits since 093d37a): test_pace.py +11/-0; test_status.py +10/-6 and the CONTRACT.md Pacer.response row changed, named in DECISIONS.md for the next verifier to rule | not-exercised | The coder does not rule changed test lines: the next verifier rules them in DECISIONS.md (entry 'A normal status ends the act's own domain's streak unless the act left that domain's error page', bullet 'Test lines for the next verifier to rule'). Diff: test-diff.txt. |
| issue proof at d0a573a: r1-coder/repro.py, b.com's second 429 after the back waits 276.4 s (open path) and 252.4 s (click path), in 240-288 s; the Done-when test and the existing reset-on-same-domain test pass; 7 of 7 mutants of this wave killed by test_pace.py + test_status.py (mutants.txt) | pass | `rf2-coder/proof-175.txt` |
| main-vs-branch regression run, fake clock, seed 0, calling Pacer.response as Run.act now does (kind and the start page's status): #175 open/click main 138/130 s (FAIL) vs fix 276/252 s; V1 seven open-redirect cycles identical to main (140,130,132,139,134,142,138 s); V2 seven new-tab result cycles identical to main (140,130,...,138 s, list.com streak ended) where d818c39 waited 140,260,529,1110,1972,2127,1901 s | pass | `rf2-coder/flows.txt` |
| real-abx rerun of r2-verifier/e2e_newtab.py, r1-verifier/e2e.py and e2e_redirect.py on the fix | not-exercised | Not run: the kickoff limits this coder to unit tests. test_status.py drives the real Run.act and check_status against a fake Chrome for a click from a 200 page and from a 429 page; the next verifier owns the real-abx reruns. |
| integration stealth-check/t_abx.py | not-exercised | Not run: the kickoff reserves t_abx.py for lane A (fixed ports); unit tests only. The fix adds no CDP call (it keeps the second element of the existing DOC_JS read) and touches no launch, focus or browser code, so no screen-state was recorded. |

### r3-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "issue-175-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 6df3e51, re-run by the verifier (506 passed, exit 0) | pass | `r3-verifier/unit.txt` |
| tests-untouched since tests commit 093d37a: no merge commits; t_abx.py untouched; this wave's changed lines (test_status.py parametrize, click-lands-elsewhere expectation, ActCDP start status, docstring; CONTRACT.md Pacer.response row) ruled accepted in DECISIONS.md ('Ruling: the #175 V2 fix wave's test lines'); net against 093d37a only the CONTRACT.md row is removed | pass | `r3-verifier/tests-untouched.txt` |
| issue proof at 6df3e51, real abx on a throwaway Chrome (CDP 9371), local a.localhost and [::1], pacing on: b's second 429 after back waits 272 s (click) and 269 s (open), both in 240-288 s, streak {'::1': 1} kept across the back; Done-when FakeTime tests and the reset-on-same-domain test pass (donewhen-tests.txt) | pass | `r3-verifier/e2e-branch.txt` |
| V2 re-check, real abx (r2-verifier/e2e_newtab.py, CDP 9375/9376): branch third click's 429 waits 137 s with the list site's streak {} after the 200, main 139 s with the same streaks; was 252 s with {'x.localhost': 2} at ba193f1. Fake clock (rf2-coder/flows.py re-run on both copies): seven new-tab cycles 140,130,132,139,134,142,138 s on main and branch | pass | `r3-verifier/newtab-branch.txt` |
| main-vs-branch regression run, same scripts on origin/main b4c1679 (git-archive copy): issue repro main 139 s / 143 s (FAIL) vs branch 272 s / 269 s; V1 redirect main 131 s vs branch 128 s (both PASS); V2 new tab main 139 s vs branch 137 s (both PASS); fake-clock flows identical on V1 and V2, branch better only on the #175 case; main does better on none | pass | `r3-verifier/e2e-main.txt` |
| mutants of the fix wave's rule, coder's mutants.py re-run on a git-archive copy of 6df3e51: 7 of 7 killed, tree clean after restore | pass | `r3-verifier/mutants.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the kickoff reserves t_abx.py for lane A (fixed ports). The fix wave touches pace.py and keeps the second element of an existing DOC_JS read in cli.py: no CDP method, launch or focus code. Screen locked (screen-state.txt: com.apple.loginwindow), so no focus check could have been exercised. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-175-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at PR head c072d48 (code at d0a573a), re-run by the reviewer: 506 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched since tests commit 093d37a: no merge commits; t_abx.py untouched; net against the base only the CONTRACT.md Pacer.response row is removed, and every changed test line has a ruling in DECISIONS.md (1263, 1296, 1343) | pass | `r1-review/tests-untouched.txt` |
| issue's Done-when proof: the FakeTime Done-when tests and test_normal_response_resets_backoff pass at 6df3e51 (r3-verifier/donewhen-tests.txt, 10 passed); real abx b's second 429 after back waits 269 s on the branch vs 143 s on main (r3-verifier/e2e-branch.txt vs e2e-main.txt), opened and confirmed by the reviewer | pass | `r1-review/../r3-verifier/e2e-branch.txt` |
| no CDP method added or removed by the diff; test_allowlist.py and TELLS.md untouched | pass | `r1-review/cdp-methods.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the kickoff reserves t_abx.py for lane A (fixed ports) and limits this role to unit tests. Pacing skips localhost/127.0.0.1, so the probe cannot reach Pacer.response; the diff adds no CDP call and touches no launch or focus code. |

Findings:
- **RV1** (should-fix) REPORT.md and the PR body describe the state before verifier round 3. REPORT.md says 're-verify and reviewer rounds pending', marks the real-abx row 'not rerun at rf2', lists the real-abx reruns as unproven ('the next verifier owns them') and the test lines as 'Needs a ruling', and has no r3-verifier gate section, although r3-verifier reran them (269 s/272 s vs main 143 s/139 s; V2 137 s vs main 139 s) and ruled the lines (DECISIONS.md:1343). The PR body repeats the same stale 'Not exercised' and 'Needs a ruling' lines and says 093d37a has added lines only, but it changes the CONTRACT.md Pacer.response row. A user reading the PR or REPORT.md would think the rf2 fix is unproven end to end. — stale-report.txt (grep of REPORT.md at c072d48 and of the PR body)

### rvf1-coder — coder round 4

gate: `{"gate": "pass", "stage": "issue-175-coder", "round": 4, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at d3a19d4 (506 passed, exit 0) | pass | `rvf1-coder/unit.txt` |
| tests-untouched: no line under abx/tests or t_abx.py changed since the r3-verified head 6df3e51, and nothing outside evidence/ but the r3 ruling in DECISIONS.md; no merge commits; the three commits that touched tests since tests commit 093d37a (0b7ce24, 3d9856d, 09e6919) are ruled in DECISIONS.md 1263, 1296, 1343 | pass | `rvf1-coder/tests-untouched.txt` |
| issue proof at d3a19d4: the #175 unit tests pass (10 passed: FakeTime Done-when cases, landed-domain, open and click resets, same-domain reset, the four Run.act cases); real abx proof is r3-verifier/e2e-branch.txt at 6df3e51, the same code (tests-untouched.txt) | pass | `rvf1-coder/donewhen-tests.txt` |
| main-vs-branch regression run, fake clock (rf2-coder/flows.py) on origin/main b4c1679 and d3a19d4: #175 click/open main 130/138 s (FAIL) vs branch 252/276 s; V1 and V2 seven cycles identical to main (140, 130, 132, 139, 134, 142, 138 s) | pass | `rvf1-coder/flows.txt` |
| RV1: REPORT.md and the PR #193 body carry none of the stale lines from r1-review/stale-report.txt; the proof rows cite r3-verifier and rvf1-coder files; REPORT.md's Gates section has the r3-verifier and r1-review tables (report.py) | pass | `rvf1-coder/stale-check.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the kickoff reserves t_abx.py for lane A (fixed ports) and limits this coder to unit tests. This wave changes only REPORT.md and the PR body; the code is unchanged since 6df3e51 (tests-untouched.txt), which adds no CDP call and touches no launch or focus code. |

### rvf1-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "issue-175-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at b60c755 (fix wave rvf1 head), re-run by the verifier: 506 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched: no merge commits since tests commit 093d37a; no line under abx/tests or stealth-check/t_abx.py and nothing outside evidence/ changed since the r3-verifier commit c072d48; net against 093d37a only the CONTRACT.md Pacer.response row changes (1/1), ruled in DECISIONS.md's three #175 Ruling entries | pass | `rvf1-verifier/tests-untouched.txt` |
| RV1 re-check: REPORT.md's prose (above ## Gates) and the PR #193 body carry none of the stale phrases from r1-review/stale-report.txt; both now say 093d37a changes the CONTRACT.md Pacer.response row; the proof rows cite r3-verifier's real-abx files and every number in them matches the raw lines (proof-rows.txt); REPORT.md's Gates section is byte-identical to report.py's output and includes r3-verifier and r1-review (report-tables.txt); PR body is 40 lines with Why/What changed/Scope/Tradeoffs/Blast Radius/Verification in order and links REPORT.md | pass | `rvf1-verifier/stale-check.txt` |
| issue proof at b60c755: the #175 Done-when unit tests pass (10 passed: FakeTime Done-when cases, landed-domain, open and click resets, same-domain reset, four Run.act cases); real-abx proof is r3-verifier/e2e-branch.txt (272 s click / 269 s open) at 6df3e51, whose code is unchanged at this head (tests-untouched.txt) | pass | `rvf1-verifier/donewhen-tests.txt` |
| main-vs-branch regression run, fake clock (rf2-coder/flows.py, deterministic seed) on a git-archive of origin/main b4c1679 and on b60c755: #175 open/click main 138/130 s (FAIL) vs branch 276/252 s (PASS); V1 and V2 seven 429/200 cycles identical to main (140,130,132,139,134,142,138 s); each side's printed Pacer.response signature confirms its own code ran | pass | `rvf1-verifier/flows.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the kickoff reserves t_abx.py for lane A (fixed ports) and limits this round to unit tests. This fix wave changes only REPORT.md, evidence files and the PR body; the code is unchanged since 6df3e51, which adds no CDP call and touches no launch or focus code. No integration run, so no screen-state was recorded. |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-175-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at PR head 794ac01, re-run by the reviewer: 506 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched: no merge commits since tests commit 093d37a; t_abx.py untouched; net against the base only the CONTRACT.md Pacer.response row is removed (test_pace.py +41/-0, test_status.py +40/-0); every changed test line across 093d37a, 3d9856d, 09e6919 has a ruling in DECISIONS.md (1268, 1302, 1352); only DECISIONS.md changed outside evidence/ since the last code commit d0a573a | pass | `r2-review/tests-untouched.txt` |
| issue's Done-when proof: real abx, b's second 429 after back waits 272 s (click) / 269 s (open) on the branch vs 139 s / 143 s on main b4c1679 (RESULT lines opened by the reviewer); the FakeTime Done-when tests and test_normal_response_resets_backoff pass in the reviewer's own suite run | pass | `r2-review/../r3-verifier/e2e-branch.txt` |
| no CDP method added or removed in abx/abx; test_allowlist.py and TELLS.md untouched | pass | `r2-review/cdp-methods.txt` |
| integration stealth-check/t_abx.py | not-exercised | Not run: the kickoff reserves t_abx.py for lane A (fixed ports) and limits this role to unit tests. Pacing skips localhost/127.0.0.1, so the probe cannot reach Pacer.response; the diff adds no CDP call and touches no launch or focus code. |

Findings:
- **RW1** (should-fix) The issue's own path still resets the streak when the page `back` lands on has no hostname. check_status falls back to the paced domain when the landed URL has none (`pace.domain_of(url) or self.domain`), so `back` from b.test's 429 page to about:blank or a file:// page (status 0) calls response('b.test', 0, 'b.test', 'act', 429), and `streak.pop(landed_domain or domain)` ends b.test's streak although nothing answered. Its next 429 waits 120 s again, the exact growth #175 removes. Main does the same, so this is not a regression. A chrome://newtab/ landing keeps the streak, because it has the host 'newtab'. The agent window is created at about:blank (chrome.py:101). Reproduced through Run.act with a fake CDP. Not checked in real Chrome: whether that about:blank stays as a back-able history entry after the first `open`. — hostless-back-branch.txt: "back from b.test page (start status 429) to 'about:blank' (status 0): backoff={}" and the same for file:///tmp/x.html; hostless-back-main.txt shows the same on b4c1679; script hostless_back.py
