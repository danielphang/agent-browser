# #175 A normal status ends the backoff streak only of the domains that answered

Status: coder round 1, verifier round 1 (V1 blocking), fix wave rf1 done; re-verify and reviewer rounds pending.

## What changed

- `abx/abx/pace.py` `Pacer.response(domain, status, landed_domain, kind="act")`: on a status other than 429/503 it
  pops the streak of the landed domain (`landed_domain or domain`), and also `domain`'s when `kind == "open"`. For
  `back` or a click the paced domain is the page the act started on (after a 429, its error page), which answered
  nothing, so its streak goes on. An `open` asked for `domain`'s URL, which answered with the page or a redirect, so
  its streak ends too (V1). Which domains a 429/503 holds and escalates is unchanged (both, #13 R2-1).
- `abx/abx/cli.py`: `Run.act` passes its kind through `check_status` to `Pacer.response` (3 lines changed).
- `DESIGN-abx.md` (Pacing, 429/503 bullet) and `abx/tests/CONTRACT.md` (`Pacer.response` row) describe the method as
  it behaves. `DECISIONS.md` records the rule, the V1 change and the remaining residual.
- Tests: 093d37a (three FakeTime cases in `test_pace.py`) and 0b7ce24 (one more FakeTime case in `test_pace.py`, a
  `Run.act` test in `test_status.py` for `open` and for a click), added lines only.

## Proof

| claim | main (8027dd3) | branch | evidence |
|---|---|---|---|
| Done-when: 429 on b.com, `back` to a.com (200), next 429 on b.com waits 240-288 s (open and click paths) | 138.2 s / 130.1 s (fail) | 276.4 s / 252.4 s | `r1-coder/repro-main.txt`, `rf1-coder/proof-175.txt` |
| same, real abx on a throwaway Chrome, local sites | 128 s / 120 s (fail) | 262 s / 267 s | `r1-verifier/e2e-main.txt`, `r1-verifier/e2e-branch.txt` (at 549f55e) |
| V1: seven `open` cycles redirecting to another site (429, then 200), fake clock | 140, 130, 132, 139, 134, 142, 138 s | identical (before the fix wave: 140 ... 1901 s) | `r1-verifier/redirect-growth.txt`, `rf1-coder/repro-after-open.txt`, `rf1-coder/repro-before.txt` |
| V1 at the cli: `open` redirecting to x.test (200) ends twitter.test's streak; a click landing there keeps it | | pass (red before the fix) | `rf1-coder/red.txt`, `rf1-coder/unit.txt` |
| mutants of the V1 fix (no open clause, kind not passed, always open, every act as open) | | 4 of 4 killed | `rf1-coder/mutants.txt` |
| full unit suite | | 503 passed | `rf1-coder/unit.txt` |
| test files since 093d37a | | added lines only | `rf1-coder/test-diff.txt` |

## Unproven / not-exercised

- The real-abx redirect run (`r1-verifier/e2e_redirect.py`) has not been rerun since the fix wave; the r2 verifier
  owns it. The cli-level test drives the real `Run.act` and `check_status` against a fake Chrome.
- `stealth-check/t_abx.py` was not run: lane A owns its ports. Pacing and backoff skip localhost and 127.0.0.1, so
  the local probe cannot reach this code. The diff adds no CDP call and touches no launch or focus code.
- Needs a ruling (the coder does not rule): the fix wave changes the `Pacer.response` row of `abx/tests/CONTRACT.md`
  again (3d9856d).

## Decisions made without you

- A click whose request a.com answered with a redirect to another site keeps a.com's streak until a.com next lands
  with a normal status: abx cannot tell that hop from a cross-site link. This errs toward waiting longer, the
  direction TELLS D12 accepts (DECISIONS.md, "An `open` also ends the opened domain's backoff streak").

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
