# #285 report: a page Chrome shows from its cache holds nothing and keeps the streak

## What changed

On main, abx handed the HTTP status of every new document after an act to `Pacer.response`, even one Chrome showed
without asking the site. `back` to a cached 429 printed `backoff: … waits 241s` and doubled the hold with nothing
sent. A `back`, or a page's own Back button, to a 200 page restored from the back/forward cache ended the streak, so
the next 429 waited 2 min instead of 4 (`r2-verifier/main-vs-branch.txt`, main column).

`Run.check_status` (`abx/abx/cli.py`, +21 −4) now calls `Pacer.response` only for a document the site sent for this
act:

- A navigation entry with `transferSize` 0 came from Chrome's HTTP cache (`TRANSFER_JS`).
- A back/forward-cache restore reads an older `performance.timeOrigin` than the page the act left, and its own
  `performance.now()` (`AGE_JS`) says it began before the command did (`Run.started`). The second test came from the
  fix wave for V285-1: each renderer process fixes its wall-clock offset once, so the order alone could hide a fresh
  429 after days of uptime or a sleep.
- Chrome's own error page (an empty-body error status) always reads `transferSize` 0, so it counts as sent. So does
  an unreadable value. Every fallback leans to main's behaviour.

A page Chrome showed from its cache still logs its status. An error status prints
`HTTP 429 (from Chrome's cache; nothing was sent)`. No new CDP method: both reads are `Runtime.evaluate` in abx's
isolated world, already allowlisted. Docs: `skills/browser/SKILL.md`, `DESIGN-abx.md` Pacing, `TELLS.md` D12,
`DECISIONS.md`.

## Proof (Done-when)

| Done-when | result | evidence |
|---|---|---|
| `test_status.py`, added lines: a cached 429 entry leaves `backoff` and `next` as they were and prints no `backoff:`; a restored page keeps the streak after `back` and after a click; a 429 fetched again still doubles it. Red on main's code (3 fail), green on the branch | pass | `r2-verifier/red-green.txt`, `r1-verifier/red-green.txt` |
| `t_abx.py` check 194: `back` to the cached [::1] 429 sends nothing, prints no `backoff:`, backoff `{::1: 1}` kept | pass | `r2-verifier/integration-2.txt` line 161 |
| `t_abx.py` check 195: `back` to a 200 page restored from the back/forward cache (its `pageshow` says so) sends nothing and keeps the streak | pass | `r2-verifier/integration-2.txt` line 162 |
| `t_abx.py` check 196 (guard): a fresh empty-body 429 still prints `backoff:` and holds ::1 | pass | `r2-verifier/integration-2.txt` line 163 |
| Full `t_abx.py`: 196 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked) | pass | `r2-verifier/integration-2.txt` line 615 |
| Main does no better than the branch on the same scripts: branch better on S1-S3, P1, P2; same on S4, P3, P4, K1 | pass | `r2-verifier/main-vs-branch.txt` |
| V285-1 fixed on real Chrome: a fresh 429 in a renderer reading 1 h early still holds at HEAD; the pre-fix code set no hold | pass | `r2-verifier/skew-head.txt`, `r2-verifier/skew-prefix.txt` |
| Unit suite after `git merge origin/main` (already up to date), macOS: 733 passed | pass | `rebased-tests.txt` |
| Every test line changed after the tests commit `35334b98` is ruled in `DECISIONS.md`; no merge commits; `abx/` and `stealth-check/` unchanged since `0c5e7695`, the code every round-2 run used | pass | `gk-tests-untouched.txt` |

The gates for every round are in `gates.txt`. The two coder verdicts gate `fail` on purpose. Each holds one
`blocking` finding the coder may not close itself: a test line it changed after the tests commit (C285-1, check 195
in `a9027aa2`; C285-R1, the `EntryCDP` fake and `age=60_000` in `5cdb075c`). The r1 verifier ruled the first and the
r2 verifier the second, both accepted (`DECISIONS.md` "Ruling: #285" entries). The r2 verifier showed `age=60_000` is
load-bearing (`r2-verifier/test-change-mutation.txt`). The last verifier (r2) and the last reviewer (r1-review) both
gate `pass`.

## Unproven or not exercised

- The five focus/frontmost checks of `t_abx.py` were not exercised in any run. The screen was locked
  (`r2-verifier/screen-state-2.txt`, `com.apple.loginwindow`). The diff touches no launch or focus code.
- V285-1's real trigger (renderer clocks skewed by days of uptime or a machine sleep) was not reproduced end to end.
  The r2 verifier injected the skew by patching `DOC_JS` in all three trees (`r2-verifier/skew.py`).
- The r2 verifier's first integration run had one FAIL, the #34 wait-popup check. That is open flake #149, which main
  has too. The rerun alone passed it (`r2-verifier/integration.txt`, `integration-2.txt`).

## Deferred

- #318: V285-3, a back/forward-cache restore going forward (a page script's `history.forward()`) still counts as an
  answer, as on main (`rf1-coder/repro/age.txt` case J, `r1-verifier/extra-branch-bfc.txt` P4).
- Open nit, not filed: V285-2 / RV285-2. Status, transfer size and age come from up to three `Runtime.evaluate`
  calls, so a document swap between them could judge one document by another's entry. Not reproduced. The reviewer
  judged the split a fair trade, since folding them into `DOC_JS` changes 15 fake lines in 12 test files.
- RV285-1 (stale "To rule" line in the PR body) is fixed in the PR body.

## Decisions made without you

All in `DECISIONS.md` under #285:

- The rule compares the two documents instead of the issue's `type == "back_forward"` after `back`, so a page's own
  Back button is covered too.
- Chrome's error page for an empty-body 429 always counts as sent. The issue's rule alone would stop holding a real
  one (an early retry, TELLS D12). The cost: a cached empty-body 429 shown again still counts, as on main.
- Fix wave rf1 keeps the `timeOrigin` order as the first test and times only a document that reads older, rather than
  deciding by age alone, which would need changed lines in five more test files' fakes (now #318).
- Two test changes after the tests commit, each ruled accepted by that round's verifier.
- Gatekeeper: merged before the loop cap with only nits open. V285-3 filed as #318; V285-2 left as a noted nit.

## Gates and checks by round

### r1-coder — coder round 1

gate: `{"gate": "fail", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests-untouched, stealth-check/t_abx.py: check 195 changed after the tests commit (a9027aa2: 10 lines removed or changed, 15 added)", "focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 1, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit 35334b98 with main's abx code: 3 new test_status.py cases fail for the bug itself (cached 429 after `back` moves the streak to {busy.test: 2}; a page restored from the back/forward cache, after `back` and after a click, empties it to {}); the guard case (a 429 fetched again doubles the streak) passes; 729 pass | pass | `r1-coder/red.txt` |
| full unit suite at HEAD a9027aa2: 732 passed | pass | `r1-coder/unit.txt` |
| issue proof (unit, Done-when): a cached 429 entry (transferSize 0) leaves backoff and next as they were and prints `HTTP 429 (from Chrome's cache; nothing was sent)`, no `backoff:`; a restored page (older timeOrigin, its first load's 200 entry) keeps the streak after `back` and after a click; a 429 fetched again still doubles it | pass | `r1-coder/proof-unit.txt` |
| issue proof (integration, Done-when, check 194 at a9027aa2): `back` to the cacheable [::1] 429 page sends nothing (server hits during back = []), prints `HTTP 429 (from Chrome's cache; nothing was sent)` and no `backoff:`, backoff {::1: 1} -> {::1: 1}, ::1 next 3 s after exit | pass | `r1-coder/integration.txt` |
| integration check 195 at a9027aa2: `back` from a no-store 429 to the 200 page before it: no request, the page's own pageshow says `restored from the back/forward cache`, backoff {::1: 1} kept | pass | `r1-coder/integration.txt` |
| integration check 196 at a9027aa2 (guard for the error-page exception): a fresh empty-body 429 (Chrome's error page, transferSize 0) prints `backoff: HTTP 429 from ::1`, streak 1 -> 2, held 281 s | pass | `r1-coder/integration.txt` |
| integration t_abx.py, lane A, screen locked, two full runs on the same abx code. Run 2 at a9027aa2: 195 PASS, 1 FAIL, 5 not exercised; its one FAIL is check 63 (#34 wait-popup), the open flake #149 that also fails on main and passed in run 1. Run 1: its one FAIL was check 195's old no-store premise, changed in a9027aa2. No check fails in both runs | pass | `r1-coder/flakes.txt` |
| main-vs-branch regression run: the same real-CLI script (repro/e2e.py, headless Chrome 158) on main's abx code and on a9027aa2. S1 cached 429 `back`: main `backoff … 241s` streak 2, branch no backoff and streak 1. S2 `back` restore and S3 page Back button: main streak {}, branch {::1: 1}. S4 fresh empty-body 429: both hold. Main does better on no step | pass | `r1-coder/main-vs-branch.txt` |
| tests-untouched, abx/tests: no line added, removed or changed after the tests commit 35334b98 | pass | `r1-coder/tests-untouched.txt` |
| tests-untouched, stealth-check/t_abx.py: check 195 changed after the tests commit (a9027aa2: 10 lines removed or changed, 15 added) | not-exercised | the coder may not rule a test change; the r1 verifier rules it in DECISIONS.md (finding C285-1; diff in tests-untouched.txt) |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked: screen-state.txt and screen-state-1.txt show com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |

Findings:
- **C285-1** (blocking) A test changed after the tests commit, with no ruling yet (Severity e). Check 195 went back to a no-store 200 page. The headed integration Chrome never puts a no-store page in its back/forward cache, so `back` fetched it again, a real 200, and abx rightly ended the streak (run 1 FAIL). The check now uses a cacheable 200 page whose own pageshow(persisted) text proves the restore. It keeps every earlier condition (no request, streak kept) and adds that proof, so it is stricter. abx/tests is untouched. — tests-untouched.txt; repro/replay195-nostore.txt (Chrome's reasons: MainResourceHasCacheControlNoStore, JsNetworkRequestReceivedCacheControlNoStoreResource, BrowsingInstanceNotSwapped); repro/replay195-cacheable.txt; integration-1.txt (run 1 FAIL detail: server hits during back=['/ok-ns']); integration.txt (run 2 PASS)

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 5cb75b88: 732 passed | pass | `r1-verifier/unit.txt` |
| issue proof (unit, Done-when): the 4 new test_status.py cases on main's code (export of origin/main 10e374c1): 3 fail for the bug (cached 429 -> streak 2; bfcache-restored 200 after back and after a click -> streak {}), the fetched-again guard passes; on the branch all 16 test_status.py cases pass | pass | `r1-verifier/red-green.txt` |
| issue proof (integration, Done-when) t_abx.py check 194: `back` to the cacheable [::1] 429 page sends nothing (server hits []), prints `HTTP 429 (from Chrome's cache; nothing was sent)` and no `backoff:`, backoff {::1: 1} -> {::1: 1}, ::1 next 1 s after exit | pass | `r1-verifier/integration.txt` |
| integration checks 195 and 196: `back` to a bfcache-restored 200 (page text says restored, no request) keeps {::1: 1}; a fresh empty-body 429 still prints backoff, streak 1 -> 2, held 261 s | pass | `r1-verifier/integration.txt` |
| integration t_abx.py full run, lane A, screen locked: 195 PASS, 1 FAIL, 5 not exercised. The one FAIL is #164 V1, open flake #209 (its key window caught the previous command's keyup, the pattern #209 describes); it passed in both coder runs on the same abx/ code, and the diff touches no type code. No check fails in more than one of the three runs | pass | `r1-verifier/flakes.txt` |
| main-vs-branch regression run, same scripts on main's export and HEAD: e2e.py S1-S4 (headless), extra.py P1-P4 (headless, bfcache on and off), replay of check 195's sequence (headed). Branch better on S1, S2, S3, P1, P2, replay195; same on S4 guard, P3 guard, P4; main better on no step | pass | `r1-verifier/main-vs-branch.txt` |
| tests-untouched: abx/tests has added lines only since main; the only changed test lines after the tests commit are t_abx.py check 195 (a9027aa2), ruled accepted in DECISIONS.md by this verifier (stricter, still fails on main: replay195-main.txt) | pass | `r1-verifier/tests-diff.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists them NOT-EXERCISED. The diff touches no launch or focus code. |

Findings:
- **V285-1** (should-fix) This is the first place abx orders two performance.timeOrigin values; #166 and #282 only test them for equality. The two documents are often in different renderer processes (a cross-site back, or a click to another site). Assumption, not reproduced: Blink turns its monotonic clock into timeOrigin with a wall-clock offset fixed once per renderer process, and the macOS monotonic clock stops while the machine sleeps. Then a process started before a sleep reports times that lag by the sleep's length. Suppose a fresh fetch lands in such an older process (Chrome reuses a live same-site process or an old spare), and doc_before sits in a newer process. The fresh document then looks older than doc_before, so sent is False. A real 429 then sets no hold and the next act retries early, which is the D12 tell. On the agent Chrome, which runs for days across sleeps, this is a plausible path. Throwaway test Chromes never sleep, so no test here can catch it. — abx/abx/cli.py check_status (`sent = (doc_before is None or doc > doc_before) and ...`); r1-coder/repro/entries.txt C/D (a restore's timeOrigin is only ~1.2 s older in a fresh Chrome, so a skew of seconds flips it); not reproduced: it needs a machine sleep between process starts

### rf1-coder — coder (fix wave rf1, after r1 verifier) round 2

gate: `{"gate": "fail", "stage": "06-code", "round": 2, "role": "coder (fix wave rf1, after r1 verifier)", "failed_checks": [], "not_exercised": ["tests-untouched: this wave changes 3 test lines in abx/tests/test_status.py (EntryCDP docstring line and signature, and the restored-page test's EntryCDP call gains age=60_000) and adds 20; t_abx.py untouched; no merge commits. The coder may not rule these; the rf1 verifier does (finding C285-R1)", "focus checks (launch frontmost restore, focus steal, new-tab focus restore x3)"], "blocking": 1, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite with the fix (733 passed: the 732 of r1 plus the new V285-1 case) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py full run at HEAD 0c5e7695, lane A, screen locked: 196 PASS, 0 FAIL, 5 not exercised; the issue's proof checks 194 (`back` to a cached [::1] 429: no request, `HTTP 429 (from Chrome's cache; nothing was sent)`, no backoff line, backoff {::1: 1} kept), 195 (`back` to a page the back/forward cache restored, its pageshow says so: no request, streak {::1: 1} kept) and 196 (fresh empty-body 429 still holds, streak 1 -> 2, held 251 s) pass | pass | `rf1-coder/integration.txt` |
| main-vs-branch regression run, real CLI (r1-coder/repro/e2e.py): branch better on S1-S3, both hold on S4, main better on no step; the branch's backoff sequence is unchanged from before this fix wave | pass | `rf1-coder/main-vs-branch.txt` |
| tests-untouched: this wave changes 3 test lines in abx/tests/test_status.py (EntryCDP docstring line and signature, and the restored-page test's EntryCDP call gains age=60_000) and adds 20; t_abx.py untouched; no merge commits. The coder may not rule these; the rf1 verifier does (finding C285-R1) | not-exercised | tests-diff.txt; ruling belongs to the rf1 verifier, not the coder |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 5 focus checks NOT-EXERCISED. The diff touches no launch or focus code. |

Findings:
- **C285-R1** (blocking) Test lines changed after the tests commit, with no ruling yet. The restored-page test's fake told a restore only by an older timeOrigin, which is the cross-process order V285-1 says not to trust. A restore is now also told by its own clock, so the fake has to answer the age read: EntryCDP gains `age` (default 0; docstring and signature changed), and the restored-page call passes age=60_000. Its assertions are unchanged. Every honest rule that drops the order alone needs this change: with the old fake, a fresh document and a restore differ only in that order. The coder may not rule this. — tests-diff.txt (3 removed or changed lines, listed at its end); DECISIONS.md #285 fix-wave entry

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore x3)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD c19571e9: 733 passed | pass | `r2-verifier/unit.txt` |
| V285-1 fix, unit: HEAD's test_status.py on the pre-fix code e355b704 fails only the new lagging-clock case (streak 1, no hold); on main's code 3 fail (the #285 bugs); at HEAD all 17 pass | pass | `r2-verifier/red-green.txt` |
| V285-1 fix, real Chrome + real CLI: a fresh no-store 429 the server answered (hits ['/busy-skew-ns']), reading 1 h older than the page the click left (DOC_JS skew patch, same in all three trees): pre-fix e355b704 prints `HTTP 429 (from Chrome's cache; nothing was sent)`, streak stays 1, ::1 not held (the D12 tell V285-1 predicted); HEAD and main print `backoff:`, streak 2, ::1 held (raw: skew-prefix.txt, skew-head.txt, skew-main.txt; script skew.py) | pass | `r2-verifier/skew-prefix.txt` |
| own-clock margin, instrumented HEAD: fresh documents begin after the command does (command minus age 17.4 to 21 ms on open/back, 882 to 990 ms on the skewed click, 16 samples); restores began long before (age 7.3 s vs command 1.0 s, 10.9 s vs 2.6 s). Causal: an act's navigation starts after Run.__init__, and both clocks are mach_absolute_time | pass | `r2-verifier/age-margin.txt` |
| issue proof (integration, Done-when): t_abx.py check 194 (`back` to the cached [::1] 429: no request, `HTTP 429 (from Chrome's cache; nothing was sent)`, no backoff line, {::1: 1} kept), 195 (bfcache restore, pageshow says restored, no request, streak kept; this is the path the AGE_JS read decides) and 196 (fresh empty-body 429 still holds, streak 1 -> 2, 245 s) all PASS | pass | `r2-verifier/integration.txt` |
| integration t_abx.py full run, lane A, screen locked. Rerun alone (no other Chrome running): 196 PASS, 0 FAIL, 5 not exercised. The first run, which overlapped my headless regression runs, had 195 PASS and 1 FAIL: the #34 wait-popup check, open flake #149 (wait took 5.7 s, past Chrome's ~5 s user-activation window, as #149 describes). It passes in the rerun, and the diff touches no tab-adoption code (rerun raw: integration-2.txt, artifacts it/; first run: integration.txt) | pass | `r2-verifier/integration-2.txt` |
| main-vs-branch regression run, same scripts this round: e2e.py S1-S4, extra.py P1-P4 (bfcache on and off), skew.py K1. Branch better on S1, S2, S3, P1, P2; same on S4, P3, P4, K1; main better on no step (raw: e2e-*.txt, extra-*.txt, skew-*.txt) | pass | `r2-verifier/main-vs-branch.txt` |
| tests-untouched: abx/tests has 3 changed lines since the tests commit 35334b98 (5cdb075c, fix wave), now ruled accepted in DECISIONS.md by this verifier; the changed age=60_000 line is load-bearing (with age=0 both restore cases fail at HEAD); t_abx.py's a9027aa2 lines were ruled by the r1 verifier; no merge commits (mutation: test-change-mutation.txt) | pass | `r2-verifier/tests-diff.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore x3) | not-exercised | screen locked: screen-state.txt and screen-state-2.txt show com.apple.loginwindow; integration.txt lists them NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-review — code reviewer (correctness, readability; lenses: minimize reader load, test behavior not implementation) round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code reviewer (correctness, readability; lenses: minimize reader load, test behavior not implementation)", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, new-tab focus restore)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 92256bf0 (code identical to 0c5e7695): 733 passed | pass | `r1-review/unit.txt` |
| tests-untouched: no merge commits since tests commit 35334b98; the only removed/changed test lines are a9027aa2 (t_abx.py check 195) and 5cdb075c (test_status.py EntryCDP signature/docstring, restored test's age=60_000), each ruled accepted in DECISIONS.md (r1 verifier line 2521, r2 verifier line 2562); no code, test or doc change since the verified code 0c5e7695 except DECISIONS.md | pass | `r1-review/tests-diff.txt` |
| issue proof (Done-when): t_abx.py checks 194 (back to cached [::1] 429: no request, no backoff line, {::1: 1} kept), 195 (bfcache restore keeps streak) and 196 (fresh empty-body 429 still holds) PASS; full run 196 PASS 0 FAIL at c19571e9, whose code equals HEAD (opened and confirmed lines 161-163 and SUMMARY) | pass | `r1-review/../r2-verifier/integration-2.txt` |
| main-vs-branch regression run: branch better on S1-S3, P1-P2, same on S4, P3, P4, K1; main better on none (opened and confirmed the table) | pass | `r1-review/../r2-verifier/main-vs-branch.txt` |
| focus checks (launch frontmost restore, focus steal, new-tab focus restore) | not-exercised | screen locked during the integration run: ../r2-verifier/screen-state-2.txt shows com.apple.loginwindow; reviewer ran no integration. The diff touches no launch or focus code. |
