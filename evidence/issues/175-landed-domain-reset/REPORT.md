# #175 A normal status ends a 429'd site's backoff streak only when that site may have answered

Status: coder round 1, verifier round 1 (V1 blocking), fix wave rf1, verifier round 2 (V2 blocking), fix wave rf2
done; re-verify and reviewer rounds pending.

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
- Tests: 093d37a and 0b7ce24 (added lines only); 09e6919 adds a FakeTime case for V2 and gives the `Run.act` test a
  start-status column. Its `click-lands-elsewhere` case now expects the streak to end, and two cases cover an act from
  the paced domain's own 429 page. These changed lines need the next verifier's ruling.

## Proof

| claim | main (b4c1679) | branch | evidence |
|---|---|---|---|
| Done-when: 429 on b.com, `back` to a.com (200), next 429 on b.com waits 240-288 s (open and click paths) | 138 s / 130 s (fail) | 276.4 s / 252.4 s | `rf2-coder/flows.txt`, `rf2-coder/proof-175.txt` |
| same, real abx on a throwaway Chrome, local sites (at ba193f1; not rerun at rf2) | 138 s / 132 s (fail) | 275 s / 259 s | `r2-verifier/e2e-main.txt`, `r2-verifier/e2e-branch.txt` |
| V1: seven `open` cycles redirecting to another site (429, then 200), fake clock | 140, 130, 132, 139, 134, 142, 138 s | identical | `rf2-coder/flows.txt` |
| V2: seven new-tab result cycles from a list page (429, then 200), fake clock | 140, 130, 132, 139, 134, 142, 138 s | identical (before rf2: 140 ... 1901 s) | `rf2-coder/flows.txt`, `rf2-coder/repro-before.txt` |
| V2 at the cli: a click from a 200 page ends the paced domain's streak; an act from its 429 page keeps it; an `open` ends it from either | | pass (click case red before the fix) | `rf2-coder/red.txt`, `rf2-coder/unit.txt` |
| mutants of the rf2 fix (rf1's rule, no `open` clause, 0 as normal, 429 as normal, main's rule, status not passed x2) | | 7 of 7 killed | `rf2-coder/mutants.txt` |
| full unit suite | | 506 passed | `rf2-coder/unit.txt` |

## Unproven / not-exercised

- The real-abx runs (`r2-verifier/e2e_newtab.py`, `r1-verifier/e2e.py`, `e2e_redirect.py`) have not been rerun on
  the rf2 fix; the next verifier owns them. The `Run.act` test drives the real `Run.act` and `check_status` against a
  fake Chrome.
- `stealth-check/t_abx.py` was not run: lane A owns its ports. Pacing and backoff skip localhost and 127.0.0.1, so
  the local probe cannot reach this code. The diff adds no CDP call and touches no launch or focus code.
- Needs a ruling (the coder does not rule): rf2 changes lines of `abx/tests/test_status.py` and the `Pacer.response`
  row of `abx/tests/CONTRACT.md` (`rf2-coder/test-diff.txt`).

## Decisions made without you

- The `open` clause stays, although the r2 verifier suggested dropping it. With the start page's status alone, an
  `open` that leaves the landing site's 429 page brings V1's growth back (`rf2-coder/mutants.txt`, M2).
- A `back` or click from a page with no HTTP status (Chrome's page for a load with no response, or an unreadable
  timing entry) keeps the paced domain's streak, as from a 429 page. That errs toward waiting longer, the direction
  TELLS D12 accepts (DECISIONS.md, "A normal status ends the act's own domain's streak unless the act left that
  domain's error page").

## Gates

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
