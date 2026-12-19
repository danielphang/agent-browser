# #175 A normal status ends a 429'd site's backoff streak only when that site may have answered

Status at 3cbebb1 (gatekeeper, burn-down loop 5): the merge rule holds. The last verifier (r4-verifier) and reviewer
(r3-review) verdicts pass with no blocking finding and no failed check (`gates.txt`). Every removed or changed test
line is ruled in DECISIONS.md (`gatekeeper-l5/tests-untouched.txt`, `gatekeeper-l5/spot-check.txt`). origin/main
5d0b1f8 is already merged, and the full unit suite passes after `git merge origin/main`: 873 passed
(`gatekeeper-l5/rebased-tests.txt`). The open nits go to #382 (Deferred, below).

Loop 4 ran coder round 1, verifier rounds 1-3 (V1 and V2 blocking, then fixed; r3 pass), fix waves rf1 and rf2,
review round 1 (RV1, fixed in rvf1 and re-checked) and review round 2 (pass-with-fixes, RW1 open). Loop 5 ran coder
wave c2 (RW1 fixed, origin/main merged), verifier round 4 (pass; it ruled merge 8df2d85's CONTRACT.md resolution
accepted) and review round 3 (pass, three nits).

## What changed

- `abx/abx/pace.py` `Pacer.response(domain, status, landed_domain, kind="act", start_status=0)`: on a status other
  than 429/503 it ends the streak of the landed domain (`landed_domain or domain`). It ends the paced `domain`'s
  streak too, unless an act other than `open` started on a page with no normal answer (`start_status` 0, 429 or
  503), such as a click on `domain`'s own 429 page. An `open` always ends it: it asked `domain`, which answered with
  the page or a redirect (V1). A click from a normal page (a results list whose links open new tabs) ends the list
  site's streak, as main does (V2). Which domains a 429/503 holds and escalates is unchanged (both, #13 R2-1).
- `abx/abx/cli.py`: `Run.act` keeps the start page's status from its existing `DOC_JS` read and passes it, with its
  kind, through `check_status` to `Pacer.response`. No new CDP call. Since the merge, that read sits inside main's
  `Crashed`/`Loading` guard (#289, #235); an `open` from a tab that cannot answer starts with status 0.
- RW1 (c2): `check_status` falls back to the paced domain only when the landed URL cannot be read. A page at a
  readable URL with no host (about:blank, a file:// page) counts as one no site sent, beside #285's cached and
  restored documents, so it holds nothing and ends no streak. Before, `domain_of(url) or self.domain` gave it to the
  paced domain. Chrome reads a file:// page as status 200 with a transferSize, and about:blank as status 0 with
  transferSize 0 (`c2-coder/probe-status0.txt`), so a status-0 rule would have missed file://.
- `DESIGN-abx.md` (429/503 bullet, one passage now: RV2) and `abx/tests/CONTRACT.md` (`Pacer.response` row)
  describe the method as it behaves. `DECISIONS.md` records the rule, the three fix waves, why the `open` clause
  stays, and RV3's heading and commit-credit fixes.
- Tests: 093d37a adds the Done-when cases to `test_pace.py` and changes the `Pacer.response` row of
  `abx/tests/CONTRACT.md`. 0b7ce24 adds lines only. Fix commit 3d9856d and tests commit 09e6919 change that row again
  (`kind`, then `start_status`). 09e6919 also gives the `Run.act` test in `test_status.py` a start-status column, adds
  two cases for an act from the paced domain's own 429 page, and flips its `click-lands-elsewhere` case to expect the
  streak to end (the old expectation pinned V2). The r1, r2 and r3 verifiers ruled each changed line accepted
  (DECISIONS.md, the three "Ruling" entries for #175). c2's 14e4c7d adds `test_a_page_with_no_host_ends_no_streak`
  (added lines only). Merge 8df2d85 kept the branch's `Pacer.response` row over main's #186 row; the r4 verifier
  ruled it accepted ("Ruling: merge 8df2d85's Pacer.response row").

## Proof at the final code (r4 verifier, code at c1deefd, main at 5d0b1f8)

Real abx drives throwaway Chromes against local sites (a.localhost, `[::1]` as the 429 site) with pacing on. The
code at the head is the same as at c1deefd: later commits change only DECISIONS.md and evidence
(`r3-review/code-since-c1deefd9.txt`).

| claim | main (5d0b1f8) | branch (c1deefd) | evidence |
|---|---|---|---|
| Done-when, unit: the FakeTime Done-when cases and the other #175 tests, RW1's included | Done-when waits 138 s / 130 s (240-288 s expected); RW1 file:// leaves `{}` | 12 passed | `r4-verifier/donewhen-tests.txt` |
| #175 after #275, real abx: the issue's path (429 on b, `abx back` to a, b again); b's next 429 waits 240-288 s | 270 s | 282 s | `r4-verifier/merge-main.txt`, `merge-branch.txt` |
| #175, real abx: click b's 429 page's link to a (200), open b again; b's streak kept, 240-288 s | 139 s, streak `{}` | 270 s, `{'::1': 1}` | `r4-verifier/merge-main.txt`, `merge-branch.txt` |
| RW1, real abx: `abx back`, the 429 page's Back button, its link to about:blank; b's streak kept, 240-288 s | 281, 286, 260 s | 287, 250, 258 s | `r4-verifier/hostless-main.txt`, `hostless-branch.txt` |
| RW1, mutants of the two changed lines | | 3 of 3 killed | `r4-verifier/mutants.txt` |
| no CDP method added or removed; `test_allowlist.py` untouched | | 0 lines | `r3-review/cdp-methods.txt` |
| integration `t_abx.py`, 4 runs (screen locked: focus checks not exercised) | | 225-227 PASS each; only #209's checks 113/114 fail, 1 of 3 repeats | `r4-verifier/integration-summary.txt` |
| full unit suite after `git merge origin/main`, macOS | | 873 passed | `gatekeeper-l5/rebased-tests.txt` |

## Proof after the merge (c2 coder, code at 487adb4, main at 149e4cc)

Real abx drives a throwaway Chrome against local sites (a.localhost, `[::1]` as the 429 site) with pacing on. The
screen was locked (`c2-coder/screen-state*.txt`).

| claim | main (149e4cc) | branch before the RW1 fix (6bbc869) | branch (487adb4) | evidence |
|---|---|---|---|---|
| RW1, unit: a click on twitter.test's 429 page that lands on a hostless page keeps its streak (about:blank / file://, Chrome's measured reads) | | pass / fail: `{}` | pass / pass | `c2-coder/red.txt`, `c2-coder/green.txt` |
| RW1, reviewer's fake CDP (transferSize read non-zero): back from b.test's 429 page to about:blank / file:// | | `{}` / `{}` | `{'b.test': 1}` / `{'b.test': 1}` | `c2-coder/hostless-back-before.txt`, `hostless-back-after.txt` |
| RW1, real abx: `abx back`, the 429 page's own Back button, and its link to about:blank; b's streak kept, its next 429 waits 240-288 s | 252, 246, 253 s | 286, 278, 242 s | 258, 274, 282 s | `c2-coder/hostless-e2e-main.txt`, `-before.txt`, `-fix.txt` |
| #175 after #275, real abx: the issue's path (click a's link to b, 429, `abx back` to a, click again); ::1's streak kept | 253 s (run 1: 275 s) | | 259 s (run 1: 247 s) | `c2-coder/after-merge-main.txt`, `after-merge-branch.txt`, `*-run1.txt` |
| #175, real abx: click b's 429 page's link to a (200), open b again; b's streak kept, 240-288 s | 126 s, streak `{}` (run 1: 121 s) | | 245 s, `{'::1': 1}` (run 1: 275 s) | `c2-coder/after-merge-main.txt`, `after-merge-branch.txt`, `*-run1.txt` |
| Done-when and #175 unit tests by name, plus RW1's | | | 12 passed | `c2-coder/donewhen-tests.txt` |
| RW1, mutants of the fix (the old fallback; `sent` without the landed-domain check) | | | 2 of 2 killed | `c2-coder/mutants.txt` |
| integration `t_abx.py`, 4 runs (screen locked: focus checks not exercised) | | | 226-227 PASS each; check 113 (#209) fails 2 of 4 | `c2-coder/integration-summary.txt`, `integration*.txt` |
| full unit suite, macOS (the loop-4 gatekeeper's run on its merge 8df2d85: 663 passed) | | | 869 passed | `c2-coder/unit.txt`, `gatekeeper/rebased-tests.txt` |

Real Chrome already kept b's streak on the three hostless paths before the fix: about:blank reads transferSize 0,
which #285 counts as not sent, and #275 paces `abx back` on the page it loads. The fix makes the rule depend on the
URL, not on that reading. The `*-run1.txt` files used a stricter check that required b's entry to be the only
streak, so their issue-back lines say FAIL where a.localhost (held by the first 429, #13 R2-1) was also still held.
Whether a.localhost's own streak survives the `back` varies from run to run on main and branch alike (main run 1
kept it, run 2 ended it): it depends on whether Chrome restored a.localhost's page (#285). For that path the code
pops the landed domain whenever it is called, as main does (inferred from `pace.py`; the branch's
`test_a_normal_status_ends_the_landed_domains_streak` pins it).

## Proof before the merge (loop 4, main at b4c1679)

Real abx runs drive a throwaway Chrome against local sites (a.localhost, x.localhost, r.localhost and `[::1]` as the
429 site) with pacing on, at 6df3e51 against origin/main b4c1679. Fake-clock and unit runs are at d3a19d4; the code is
the same. #275 has since changed main's `back`.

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

- Focus checks: the screen was locked for every integration run in loop 5 (`c2-coder/screen-state*.txt`,
  `r4-verifier/screen-state*.txt`), so `t_abx.py`'s 9 focus and frontmost checks are not exercised. The diff touches
  no launch or focus code.
- RW1's file:// case is proven through `Run.act` with Chrome's measured reads (`c2-coder/green.txt`,
  `probe-status0.txt`) and mutants (`r4-verifier/mutants.txt`), not through a real act. An act on an http page
  that lands on a file:// page was not tried; Chrome is expected to block such a link (assumption, not measured).
- Since #275, a `back` from a 429/503 page to a history entry that redirects to a third site keeps the paced
  domain's streak, although that domain answered with the redirect. That errs toward waiting longer; it is not
  tested (C2-1, deferred to #382).
- No test pins the 503 half of the start-status rule (RV5-3, `r3-review/mutant-start-503.txt`; deferred to #382).

## Deferred

#382 holds the open nits, each with its evidence path and suggested fix:

- C2-1: a `back` through a redirecting history entry keeps the destination's streak (`c2-coder/verdict.json`).
- C2-2 and RV5-2: the `Pacer.response` row of `abx/tests/CONTRACT.md` and a `test_pace.py` docstring describe
  `back` as it was before #275 (`c2-coder/verdict.json`, `r3-review/verdict.json`). Changing them needs a verifier's
  ruling.
- RV5-3: no test for a click from a 503 start page (`r3-review/verdict.json`).

RV5-1 (stale status line here and in the PR body) is fixed by this report. V4-1 and C2-3 (check 113/114 key-window
failures) are #209, which main also fails.

## Filed from this issue

- #195: the `backoff:` line names the landed domain but prints the longest wait of both held domains (found by the r2
  verifier; main has the same shape).
- #382: the follow-up above.

## Decisions made without you

- The `open` clause stays, although the r2 verifier suggested dropping it. With the start page's status alone, an
  `open` that leaves the landing site's 429 page brings V1's growth back (`r3-verifier/mutants.txt`, M2).
- A click or other act from a page with no HTTP status (Chrome's page for a load with no response, or an unreadable
  timing entry) keeps the paced domain's streak, as from a 429 page. That errs toward waiting longer, the direction
  TELLS D12 accepts (DECISIONS.md, "A normal status ends the act's own domain's streak unless the act left that
  domain's error page").
- RW1's rule is "a page at a URL with no host is no site's answer", not the reviewer's "status 0 is no answer":
  Chrome reads a file:// page as status 200 (`c2-coder/probe-status0.txt`). A status-0 rule was written first and
  dropped before push.
- RW2 (one boolean in place of `kind` and `start_status`) is not taken: it changes the `Pacer.response` signature that
  `test_pace.py` calls, so test lines would change and need a ruling, for a readability nit. The docstring and DESIGN
  wording it asked for are done.
- The #275 interaction above is left as is (rare, errs toward waiting longer) and goes to #382.
- PR #193 merges with four nits open, deferred to #382, below the loop cap: a fix wave runs only for should-fix
  findings (DECISIONS.md, "#175's open nits go to follow-up #382").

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

### c2-coder — coder round 5

gate: `{"gate": "pass", "stage": "issue-175-coder", "round": 5, "role": "coder", "failed_checks": [], "not_exercised": ["ruling for merge 8df2d85's conflict resolution in abx/tests/CONTRACT.md (the branch's Pacer.response row kept over main's #186 rewording of the old row)", "focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run before the RW1 fix (merge 6bbc869 plus tests commit 14e4c7d): test_a_page_with_no_host_ends_no_streak[file] fails for the right reason, the streak is ended ({} where {'twitter.test': 1} is expected); [about-blank] passes already, since Chrome's about:blank reads transferSize 0, which #285 treats as not sent | pass | `c2-coder/red.txt` |
| unit suite at 487adb4, macOS: 869 passed, exit 0 (the post-merge run the merge rule asks for) | pass | `c2-coder/unit.txt` |
| unit suite after merging origin/main 5d0b1f8 (#270, t_abx.py reporting; abx/abx unchanged) into the evidence commit, at merge 7683f3f, macOS: 873 passed, exit 0; the merge's only conflict is DECISIONS.md (both append) and its remerge diff over abx/tests and t_abx.py is empty (merge2-check.txt) | pass | `c2-coder/rebased-tests.txt` |
| tests-untouched for this wave: tests commit 14e4c7d and fix commit 487adb4 remove or change no test line (0 lines); merge 6bbc869's resolution of test_status.py keeps both sides (markers and blank lines only); t_abx.py untouched | pass | `c2-coder/tests-untouched.txt` |
| ruling for merge 8df2d85's conflict resolution in abx/tests/CONTRACT.md (the branch's Pacer.response row kept over main's #186 rewording of the old row) | not-exercised | The coder does not rule; this round's verifier rules it in DECISIONS.md. Diff: tests-untouched.txt, section 'remerge-diff 8df2d85f'. |
| issue proof: the Done-when FakeTime tests, the same-domain reset, the landed/open/click resets, the four Run.act cases and RW1's two cases pass at 487adb4 (12 passed); the Done-when test still fails on main 149e4cc's pace.py, 138 s / 130 s where 240-288 s is expected (donewhen-on-main.txt) | pass | `c2-coder/donewhen-tests.txt` |
| RW1 fix, unit and mutants: test_a_page_with_no_host_ends_no_streak passes after the fix (green.txt); the old fallback and a `sent` without the landed-domain check each fail it (2 of 2 mutants killed); the reviewer's fake-CDP repro now keeps {'b.test': 1} for about:blank and file:// (hostless-back-after.txt vs hostless-back-before.txt) | pass | `c2-coder/mutants.txt` |
| main-vs-branch regression run after the merge, real abx, local pages, pacing on: a click on b's 429 page's link to a, then open b: main 126 s with b's streak ended, branch 245 s with {'::1': 1} kept (run 1: 121 s vs 275 s); the issue's back path: main 253 s, branch 259 s, ::1's streak kept on both since #275 (run 1: 275 s vs 247 s); RW1's three hostless paths (abx back, the page's Back button, its about:blank link): main 252/246/253 s, branch before the fix 286/278/242 s, branch 258/274/282 s, b's streak kept on all | pass | `c2-coder/after-merge-branch.txt` |
| Chrome's own reads on hostless pages (probe through a second CDP connection): about:blank status 0 / transferSize 0 after a link or history.back(); a file:// page status 200 / transferSize 334 | pass | `c2-coder/probe-status0.txt` |
| integration stealth-check/t_abx.py at 487adb4 (CDP 9335, web 8771), 4 runs: 226-227 PASS and 9 not exercised (screen locked) each; every check passes in every run except check 113 (#164 V1, 'a focusable icon ...'), which fails in 2 of 4 (the first run and repeat 3) with issue #209's stray-keyup signature, a harness problem main already has (finding C2-3) | pass | `c2-coder/integration-summary.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | Screen locked for every run (screen-state.txt, screen-state-rep*.txt: com.apple.loginwindow); t_abx.py reports them NOT EXERCISED. The diff touches no launch or focus code. |

### r4-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "issue-175-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py (9 per run)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at c1deefd9 (branch head, origin/main 5d0b1f8 merged), macOS: 873 passed, exit 0 | pass | `r4-verifier/unit.txt` |
| tests-untouched for the fix wave since 36abbb9: tests commit 14e4c7d adds lines only; fix commit 487adb4 touches no test file; merge 6bbc869 keeps both sides of test_status.py; merge 7683f3f's remerge diff over abx/tests and t_abx.py is empty; merge 8df2d85 keeps the branch's Pacer.response row of abx/tests/CONTRACT.md over main's #186 row, ruled accepted by this verifier in DECISIONS.md ('Ruling: merge 8df2d85's Pacer.response row') | pass | `r4-verifier/tests-untouched.txt` |
| issue proof: the Done-when FakeTime tests and the other #175 tests (12) pass on the branch; with main 5d0b1f8's abx/abx (fresh venv, import path printed) the Done-when tests fail with 138 s and 130 s where 240-288 s is expected, and the RW1 file:// case fails with {} where {'twitter.test': 1} is expected | pass | `r4-verifier/donewhen-tests.txt` |
| RW1 fix, mutants: each mutant is a fresh copy without the copied venv, its imported cli.py printed; unmutated 106 passed; reverting the fallback line, the `domain and` in `sent`, or both, each fails test_a_page_with_no_host_ends_no_streak[file] (3 of 3 killed) | pass | `r4-verifier/mutants.txt` |
| RW1 in real Chrome, branch: open b (429), then `abx back`, a click on the page's history.back() button, or a click on its about:blank link; each lands on about:blank, b's streak stays {'::1': 1}, and b's next 429 waits 287, 250, 258 s (240-288 expected); b's server saw exactly two document hits per path | pass | `r4-verifier/hostless-branch.txt` |
| main-vs-branch regression run, real abx, local pages, pacing on, run concurrently: the issue's back path keeps b's streak on both (main 270 s, branch 282 s; #275 on main); a click from b's 429 page to a then open b: main 139 s with the streak ended, branch 270 s with {'::1': 1} kept; the three hostless paths keep the streak on main (281/286/260 s) and on the branch (287/250/258 s). The branch never does worse than main. | pass | `r4-verifier/flows.txt` |
| integration stealth-check/t_abx.py at c1deefd9 (CDP 9335, web 8771), 4 runs of the same command: every check other than #209's two key-window checks (113 #164 V1, 114 #164 RV1) passes in all 4 runs, the seven 429 checks included; 113 failed in runs 1 and repeat 2, 114 in repeat 2, all with #209's signature (finding V4-1) | pass | `r4-verifier/integration-summary.txt` |
| focus and frontmost checks in t_abx.py (9 per run) | not-exercised | Screen locked before every run (screen-state.txt, screen-state-rep1..3.txt: com.apple.loginwindow); t_abx.py prints them NOT-EXERCISED. The diff touches no launch or focus code. |

### r3-review — code-reviewer round 3

gate: `{"gate": "pass", "stage": "issue-175-review", "round": 3, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py at this head", "main-vs-branch regression run, real abx"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 37a89a24 (origin/main 5d0b1f89 already merged), macOS: 873 passed, exit 0 | pass | `r3-review/unit.txt` |
| tests-untouched: first-parent non-merge commits since tests commit 093d37ae remove or change test lines only in 09e69192 (test_status.py Run.act test, CONTRACT.md row) and 3d9856d2 (CONTRACT.md row); merge 6bbc869 keeps both sides of test_status.py, 7683f3f's remerge diff is empty, 8df2d85 keeps the branch's CONTRACT.md row. Each is ruled in DECISIONS.md (r1, r2, r3 verifier rulings; r4 ruling of merge 8df2d85) | pass | `r3-review/tests-untouched.txt` |
| issue proof: the 11 #175 tests pass on the branch; with main 5d0b1f89's abx/abx the Done-when test (test_a_normal_status_on_another_domain_keeps_the_streak, both params) and the RW1 file:// case fail | pass | `r3-review/donewhen.txt` |
| integration stealth-check/t_abx.py at this head | not-exercised | Reviewer role. The only non-evidence change after c1deefd9 is DECISIONS.md (code-since-c1deefd9.txt); the r4 verifier ran t_abx.py 4 times at c1deefd9 (../r4-verifier/integration-summary.txt). |
| main-vs-branch regression run, real abx | not-exercised | Reviewer role; not rerun. Spot-checked ../r4-verifier/flows.txt and merge-main.txt: click-home main 139 s with b's streak ended, branch 270 s with it kept; issue-back and the three hostless paths pass on both. Same code as this head (code-since-c1deefd9.txt). |
