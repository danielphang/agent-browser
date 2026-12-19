# #171 report: `abx back` reports the page it went back to, even when the page being left delays the back

**Status: ready for review.** Burn-down loop 5 ran one coder round on the open findings (`c2-coder/`). The coder
merged `origin/main` (`7b34b0c`), fixed the blocking review finding RV2-1, and fixed two more backs that waited out
the 10 s bound for the same reason. The narrowed re-verify and a reviewer round have not run on this wave yet.

**Goal.** `abx back` prints the `url=` of the page it went back to. If it prints the page it left, an agent that reads
`url=` (as SKILL.md says) thinks back did nothing, runs it again and goes back two pages.

**What changed.**
- `abx/abx/cli.py` `cmd_back` reads `ENTRY_JS` = `[performance.timeOrigin, location.href]` before the back, then
  settles. If settle stopped while the page still answers with that value and Chrome's history still points at the
  previous entry, `back` waits up to 10 s from the back for either to change, then settles again. A back to an entry
  whose URL equals the current entry's URL (an entry the page pushed, or an iframe's) never waits. No new CDP method,
  no TELLS row.
- Tests: `abx/tests/test_back_commit.py` (11 tests) drives the real `Run`/`cmd_back`/`Tab` on a fake Chrome and clock.
  `stealth-check/t_abx.py` gains the issue's route and the V1 case (`www/back.html`, `www/backframe.html`, the
  `nostore` route in `server.py`).
- `DECISIONS.md` (#171 entries) and `DESIGN-abx.md` describe the new `back`.

**Proof.**
- V1, the defect the r1 verifier found (a cross-site iframe whose `beforeunload` delays the back): main `7b34b0c`
  prints the page it left in 10/10 runs. The branch at `51d0b06` prints the page it went back to in 10/10, and the tab
  is there (`c2-coder/regress/main-vs-branch.txt` rows F, D and R; `c2-coder/main-vs-branch.txt` row V).
- The issue's own route (a slow no-store page that Chrome fetches again) prints `url=S` on both trees: main
  2.84-2.87 s, branch 2.82-2.88 s (the same files, rows A). Both #171 t_abx checks pass.
- RV2-1 is fixed. A same-page `#below` back on an opaque-origin page took 11.16-11.22 s at `e33022b` and takes 1.10 s
  at `51d0b06`; main takes 1.13-1.15 s (`c2-coder/main-vs-branch.txt` row P). An entry an opaque-origin page pushed
  with its own URL (row Q) and an iframe's entry (row F) waited out the bound the same way and now take 1.12-1.14 s.
- Integration at `51d0b06`: 234 PASS, 0 FAIL, 11 not exercised (`c2-coder/integration.txt`).
- Unit: 930 passed (`c2-coder/pytest.txt`). Each condition of the wait has a test that fails without it: the URL
  gate, `location.href`, `timeOrigin`, the dropped-back check, the 10 s bound and the wait itself
  (`c2-coder/mutants.txt`).

**Main vs branch at `51d0b06`.** In 28 runs of the r3 verifier's harness per tree, main never prints a right url= that
the branch misses. Every case takes the same time within 0.06 s except the recorded bound: with a 12 s iframe
`beforeunload` both print the page left, main at 1.11 s and the branch at 11.16 s (`c2-coder/regress/main-vs-branch.txt`
row M). The 14 runs per tree of `c2-coder/repro_c2.py` show the same (`c2-coder/main-vs-branch.txt`).

**Test lines changed, ruling pending.** The merge `e33022b` moves the two #171 check names to the end of `ALL_CHECKS`
and changes their indices from 131 and 132 to 235 and 236. It also adds four lines to the fake Chrome, which answers
main's new `AGE_JS` and `TRANSFER_JS` reads. Commit `9f7e722` changes the fake's history line (with `same_doc` it
lists the previous entry under L's URL, as Chrome does) and one docstring line. DECISIONS.md "#171 c2 coder" lists
each for the next verifier to rule (`c2-coder/tests-diff.txt`, `c2-coder/remerge-diff-tests.txt`).

**Unproven / not exercised.** The focus checks and the prerender check did not run: the screen was locked
(`c2-coder/screen-state.txt`). The diff does not touch `chrome.py` launch or focus code or the `restore_front` flow.
Only Chrome 158 was measured. A dropped back caused by a download was not measured. If Chrome starts holding the
page's calls in the few milliseconds between settle's last poll on the page being left and the next read, `back`
prints the right url= without a second settle, as main does; not observed (C2-1).

**Deferred and found along the way.** Not at the loop cap, so nothing is deferred. Filed in loop 4, out of scope:
#235 (a previous page slower than 15 s made `back` exit 3; main has fixed it and closed the issue) and #236 (when the
10 s wait runs out with the back still pending, say so instead of printing the page left). This round found nothing
new outside the issue.

**Decisions made without you.**
1. The wait stops 10 s after the back. On a timeout, back prints where the tab is, which main prints at once (row M).
2. "Chrome dropped the back" is read from `Page.getNavigationHistory`, already allowlisted and browser-side.
3. Only the issue's route and V1 are standing t_abx checks. The 204, same-URL, `#hash`, opaque-origin, iframe and
   sign-in paths have unit tests and real-CLI runs.
4. The issue's route uses a cookie so Chrome fetches the no-store page again; `no-store` alone is restored from the
   back/forward cache on Chrome 158.
5. Gatekeeper, loop 4: four proposals of the same slow-back defect were filed once (#235); the #164 RV1 flake went to
   #209 as a comment instead of a duplicate issue.
6. Loop 5: a back to an entry with the same URL skips the wait, because it prints the same url= either way. The
   reviewer's narrower fix (add `location.href` only) left two such backs waiting 10 s.
7. Loop 5: `back` settles before it checks whether the back is still pending. Waiting first made the issue's route
   0.3 s slower than main after main's own changes (`c2-coder/trace-a/summary.txt`).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-171-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: commit f97a3a2 holds only tests (server.py `nostore` route, www/back.html, one t_abx.py check; 38 lines added, 0 removed) | pass | `r1-coder/tests-diff.txt` |
| full unit suite (cd abx && uv run pytest -q) at f97a3a2: 596 passed | pass | `r1-coder/pytest.txt` |
| issue proof, real CLI on local pages: open back.html?nostore (2 s, no-store), click Next page, back prints url=S and the server saw S twice (Chrome fetched it again); t_abx.py check PASS at f97a3a2 (back 3.2 s, GETs=2), and on main via repro.py 3/3 same-site and 3/3 cross-site (repro-main.jsonl) | pass | `r1-coder/integration.txt` |
| tests-untouched diff: nothing under abx/tests or in stealth-check/t_abx.py changed after f97a3a2 | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py at f97a3a2 (lane A, screen locked): 131 PASS, 0 FAIL, 5 not exercised | pass | `r1-coder/integration.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt NOT-EXERCISED lines |
| main-vs-branch regression run | not-exercised | No abx or skill change on this branch (abx-diff.txt: empty for abx/ and skills/), so main and branch run the same abx code; repro-main.jsonl is the main run |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-171-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 1, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 54f8966: 596 passed, exit 0 | pass | `r1-verifier/pytest.txt` |
| integration t_abx.py at 54f8966, two runs (screen locked): each 130 PASS, 1 FAIL, 5 not exercised. The two FAILs differ and are known main flakes: run 1 #164 RV1 (key list starts with the previous command's keyup in latefield2, the #209 key-window signature; same FAIL in 166/167/169 evidence), run 2 #34 wait popup (/waitpopup.html?popup=1 never requested, #149). Each passes in the other run; the new #171 check PASSES in both (back 3.2 s, server GETs=2) | pass | `r1-verifier/flakes.txt` |
| tests-untouched diff: nothing under abx/tests or in stealth-check/t_abx.py changed after the tests commit f97a3a2; no merge commits; the tests commit adds lines only; server.py's later change is comment-only (ruled in DECISIONS.md) | pass | `r1-verifier/tests-diff.txt` |
| issue's Done-when route as written, real CLI on local pages: open back.html?nostore (2 s, no-store), click Next page (sets a cookie so Chrome must fetch S again), back prints url=S; 3/3 main, 3/3 branch, server GETs of S = 2 in every run; plus the t_abx check PASS in both integration runs | pass | `r1-verifier/main-vs-branch.txt` |
| main-vs-branch regression run (repro_v.py, same 15 runs per tree: issue route, main-frame beforeunload 0/1500/3000 ms, slow body): identical results, 15/15 url=S on both, back seconds within 0.05 s, 2 GETs each; repro_iframe.py path D also identical on both (wrong url= in 6/6 on each). Main never does better. | pass | `r1-verifier/main-vs-branch.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen locked: screen-state.txt, screen-state-run2.txt and screen-state-repro.txt show com.apple.loginwindow; integration.txt NOT-EXERCISED lines 4, 140, 145-147 |

Findings:
- **V1** (blocking) The issue's defect is real on Chrome 158, and this PR closes #171 saying it is not. When the page being left contains a cross-site iframe whose beforeunload takes a while (1.5 s or 3 s here; any busy third-party frame delays its beforeunload ack the same way), Chrome waits for that frame before it starts the history navigation. The main frame stays in its own, free process, so it answers settle's reads, calm and `complete`. settle stops after about 0.9 s, and `abx back` prints `ok` with the url= of the page it LEFT, in 1.15 s. 6 s later the tab is on the previous page (snapshot shows back.html?nostore · Back test; the server fetched it a second time). The pending-message hold the PR relies on only starts when the navigation starts, so it does not cover this window. An agent that reads url= as SKILL.md says runs back again and goes back two pages: the exact user impact in the issue. Same on main (pre-existing in abx), but this PR's purpose is to fix or close #171, and closing it buries a reproduced defect. Severity (b): abx reports a result that is not where the act landed. — repro-iframe-branch.jsonl (6/6 wrong url= at bu=1500 and 3000, 3/3 right at bu=0); repro-iframe-main.jsonl (same on main); repro-iframe-after.jsonl (snapshot 6 s later is on S, 2/2); repro-iframe-branch.transcript.txt; www-extra/bunextfr.html, www-extra/bufr.html
- **V2** (should-fix) The stated mechanism is broader than the raw files show. Chrome holds messages only once the navigation has started, which is after the beforeunload of every frame. With a beforeunload listener on the page being left, a read sent 3 ms after navigateToHistoryEntry answered was answered by the page being left: at 6 ms with a 0 ms handler, and at 1.504 s with a 1500 ms handler (queued behind it). The coder's probe page had no beforeunload, so it showed the hold from 5 ms. In the main-frame case settle still lands right (its first poll is at 0.3 s and it needs three equal polls; 15/15 url=S on main and branch), but the decision record would mislead the next reader, and V1 shows where it is wrong in practice. — pending-probe-v.jsonl; pending-probe-v-run.txt; main-vs-branch.txt (scenario B rows)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-171-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| reproduce V1 first, at efd5e81 (abx = main): the verifier's repro_iframe.py prints the url= of the page being left in 6/6 runs at 1500/3000 ms, right in 3/3 at 0 ms | pass | `rf1-coder/repro-iframe-before.jsonl` |
| tests first: commit 9c7a99b adds test_back_commit.py (7 tests), one t_abx.py check and www/backframe.html; red before the fix: 4 failed (the late-commit cases print the page left), 3 passed (guards); real CLI: backframe.html case 0/3 (repro-red.jsonl F rows) | pass | `rf1-coder/red.txt` |
| each condition of the fix is pinned: a test fails when the drop check, the entry key, the timeOrigin or the wait is removed | pass | `rf1-coder/mutants.txt` |
| full unit suite (cd abx && uv run pytest -q) at ebc7fe2: 603 passed | pass | `rf1-coder/pytest.txt` |
| V1 fixed, the verifier's own reproduction at ebc7fe2: right url= in 9/9 runs (0, 1500, 3000 ms), back 3.2 / 4.7 / 6.2 s, previous page fetched twice | pass | `rf1-coder/repro-iframe-after.jsonl` |
| issue's Done-when, real CLI: back.html?nostore (2 s, no-store), click Next page, back prints url=S, server saw S twice: 3/3 at ebc7fe2 (main-vs-branch.txt row A) and the t_abx #171 check PASS (3.2 s) | pass | `rf1-coder/main-vs-branch.txt` |
| main-vs-branch regression run, real CLI, 3 runs per case: V1 0/3 on main, 3/3 on the branch; the issue's route, "Leave site?" dismissed, same-URL entry, #hash and back/forward cache print the same url= as main in the same time within noise (bfcache 1.48 -> 1.19 s); the verifier's A/B/C scenarios (main-frame beforeunload 0/1.5/3 s, slow body) match main's r1 run 15/15 | pass | `rf1-coder/main-vs-branch.txt` |
| tests-untouched diff: 0 removed or changed lines under abx/tests and in stealth-check/t_abx.py since the r1 tests commit f97a3a2; this wave adds lines only | pass | `rf1-coder/tests-diff.txt` |
| integration t_abx.py at ebc7fe2 (lane A, screen locked), two runs: run 1 131 PASS, 1 FAIL, 5 not exercised; run 2 132 PASS, 0 FAIL, 5 not exercised. Run 1's only FAIL is the open #209 flake (#164 V1: its key list starts with the previous command's keyup); it passes in run 2. Both #171 checks PASS in both runs (V1: back 4.7 s, server GETs=2) | pass | `rf1-coder/flakes.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen locked: screen-state.txt (com.apple.loginwindow); integration.txt NOT-EXERCISED lines 4, 141, 146-148 |

### rf2-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-171-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at da14a2e: 603 passed | pass | `rf2-coder/pytest.txt` |
| tests-untouched diff: no merge commits; 0 removed or changed lines under abx/tests and in stealth-check/t_abx.py since the r1 tests commit f97a3a2; nothing after the rf1 tests commit 9c7a99b; this wave changes no code and no test | pass | `rf2-coder/tests-diff.txt` |
| issue's proof, real CLI on local pages with the r2 verifier's repro_r2.py at da14a2e: the issue's route (back.html?nostore, 2 s, no-store; click Next page; back) prints url=S 3/3 with S fetched twice (row A); V1 (cross-site iframe beforeunload 1.5 s / 3 s) prints the page it went back to 3/3 and 3/3 (rows F, D), where main prints the page it left 0/3 and 0/3 | pass | `rf2-coder/main-vs-branch.txt` |
| main-vs-branch regression run, same harness on main 826c34a (git archive) and the branch, 3 runs per scenario: main never prints a right url= the branch misses. Same url= in about the same time for the issue's route, "Leave site?" dismissed, same-URL entry, #hash and a previous entry that now answers 204 (K, 1.18-1.19 vs 1.19 s, so the 204 drop ends the wait at once). Back/forward cache and opaque-origin back are 0.3 s faster (1.48 -> 1.19 s, 1.45-1.50 -> 1.19-1.20 s). M (iframe beforeunload 12 s, past the 10 s bound, 1 run): both print the page left, main at 1.15 s, branch at 11.29 s, which is the recorded 10 s bound (DECISIONS.md #171) | pass | `rf2-coder/main-vs-branch.txt` |
| integration t_abx.py at da14a2e (lane A, screen locked): 132 PASS, 0 FAIL, 5 not exercised; both #171 checks PASS (issue route: back 3.2 s; V1: back 4.7 s, server GETs=2) | pass | `rf2-coder/integration.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen locked: screen-state.txt and screen-state-repro.txt show com.apple.loginwindow; integration.txt NOT-EXERCISED lines 4, 141, 146-148 |

### r3-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "issue-171-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 58ab48f: 603 passed, exit 0 | pass | `r3-verifier/pytest.txt` |
| tests-untouched diff at 58ab48f: no merge commits; since the r1 tests commit f97a3a2 the only commit touching abx/tests or stealth-check/t_abx.py is the rf1 tests commit 9c7a99b (136+17 lines added, 0 removed); 0 removed or changed test lines; nothing after 9c7a99b; no ruling needed (additions only) | pass | `r3-verifier/tests-diff.txt` |
| issue's Done-when proof, real CLI on local pages (repro_r3.py, branch 58ab48f): the issue's route (back.html?nostore 2 s no-store, click Next page, back) prints url=S 3/3, tab really on S right after back 3/3, server GETs of S = 2; V1 (cross-site iframe beforeunload 1.5 s backframe.html / 3 s bunextfr.html) prints the page it went back to 3/3 and 3/3 with the tab there, where main prints the page it left 0/3 and 0/3; new R (V1 with a fast cacheable S, 1.5 s iframe) 2/2 on the branch vs 0/2 on main; plus both #171 t_abx checks PASS | pass | `r3-verifier/main-vs-branch.txt` |
| the fix is what turns the new unit tests green: HEAD's tests with main 826c34a's cli.py give 4 failed (the late-commit cases), 3 passed (guards) | pass | `r3-verifier/red-without-fix.txt` |
| main-vs-branch regression run, same repro_r3.py on main 826c34a (git archive) and branch 58ab48f, 28 runs per tree, 13 scenarios: main never prints a right url= (or has the tab on the right page) where the branch misses. Same url= in the same time for the issue's route (3.21-3.24 vs 3.21-3.22 s), main-frame beforeunload 1.5 s (4.71-4.72 vs 4.70-4.71 s), "Leave site?" dismissed, same-URL entry, #hash, 204-dropped back (1.19 vs 1.19-1.20 s). Branch 0.3 s faster for back/forward cache, opaque-origin and the new chrome-error-page case (1.50-1.51 -> 1.19-1.22 s). Bound M (12 s iframe beforeunload, 1 run): both print the page left, main 1.15 s, branch 11.28 s = the recorded 10 s bound + settle (DECISIONS.md #171, PR Tradeoffs) | pass | `r3-verifier/main-vs-branch.txt` |
| integration t_abx.py at 58ab48f (lane A, screen locked): 132 PASS, 0 FAIL, 5 not exercised, exit 0; both #171 checks PASS (issue route back 3.2 s GETs=2; V1 back 4.7 s GETs=2) | pass | `r3-verifier/integration.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen locked: screen-state.txt, screen-state-repro.txt and screen-state-integration.txt show com.apple.loginwindow; integration.txt NOT-EXERCISED lines |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-171-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at c477cc5: 603 passed, exit 0 | pass | `r1-review/pytest.txt` |
| tests-untouched diff: since the tests commit f97a3a2 the only commit touching abx/tests or stealth-check/t_abx.py is 9c7a99b, additions only; 0 removed or changed test lines; no merge commits (server.py's comment move in 54f8966 is ruled in DECISIONS.md) | pass | `r1-review/tests-diff.txt` |

Findings:
- **R1** (should-fix) The 10 s bound is the only thing that ends the wait when Chrome never commits and never drops the back, and no test pins it. Removing `time.monotonic() < end and` from the loop keeps all 7 new tests green, and with that mutant a back Chrome holds forever makes `abx back` hang instead of returning after 10 s. Every other condition of the fix has a test that fails without it (rf1-coder/mutants.txt); the bound does not. — bound-mutant.txt: mutant passes tests/test_back_commit.py 7/7; a probe using the PR's own `back` fixture with no commit_s/drop_s passes on HEAD (10 <= secs < 12, prints url=http://x/l) and runs past a 60 s wall timeout on the mutant

### rvf1-coder — coder round 4

gate: `{"gate": "pass", "stage": "issue-171-code", "round": 4, "role": "coder", "failed_checks": [], "not_exercised": ["integration run, issue's proof, main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fixed, the 10 s bound is pinned: test_back_commit.py passes 8/8 on the branch; with `time.monotonic() < end and` removed from cmd_back's wait loop the new test fails in 0.06 s (AssertionError from the fake clock at 60 s, 1 failed, 7 passed); without the fake-clock cap line the reviewer's proposed test alone hangs until killed at a 30 s wall timeout (exit 142) | pass | `rvf1-coder/bound-mutant.txt` |
| full unit suite (cd abx && uv run pytest -q) at d261447 plus this wave's test, committed unchanged as 7b7c5e4: 604 passed (603 + the new test), exit 0 | pass | `rvf1-coder/pytest.txt` |
| tests-untouched diff: no merge commits since the tests commit f97a3a2; the commits touching abx/tests or stealth-check/t_abx.py are 9c7a99b and this wave's 7b7c5e4, 0 removed or changed lines; 7b7c5e4 adds 7 lines (one fake-clock assert in the back fixture, one test), so no ruling is needed | pass | `rvf1-coder/tests-diff.txt` |
| integration run, issue's proof, main-vs-branch regression run | not-exercised | Test-only wave: code-diff.txt shows git diff c477cc5..7b7c5e4 touches abx/tests/test_back_commit.py and r1-review evidence only, nothing under abx/abx, stealth-check, skills or the design docs. These ran on identical production code in ../r3-verifier/integration.txt and ../r3-verifier/main-vs-branch.txt at c477cc5. |

### rvf1-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "issue-171-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["integration run, issue's proof, main-vs-branch regression run at this head"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 fixed: at HEAD 81afc76 test_back_commit.py passes 8/8. On git-archive copies of HEAD, the new test test_back_chrome_neither_commits_nor_drops_gives_up_after_10s_on_the_page_it_left fails when the bound is removed (fake-clock 60 s assert, 0.20 s wall, no hang), when it is 20 s (secs 21.118 >= 12) and when it is 5 s (secs 5.968 < 10). On HEAD a probe prints secs=11.018 and lines ['url=http://x/l title=Page L']: the 10 s bound plus about 1 s of settle's calm polls, inside [10, 12) | pass | `rvf1-verifier/bound-mutants.txt` |
| full unit suite (cd abx && uv run pytest -q) at 81afc76: 604 passed, exit 0 | pass | `rvf1-verifier/pytest.txt` |
| tests-untouched diff: no merge commits since tests commit f97a3a2; first-parent commits touching abx/tests or stealth-check/t_abx.py are 9c7a99b and 7b7c5e4 with 0 removed or changed lines (7b7c5e4 adds 7 lines), so no ruling needed | pass | `rvf1-verifier/tests-diff.txt` |
| integration run, issue's proof, main-vs-branch regression run at this head | not-exercised | Not rerun: this wave changes no browser behaviour. prod-diff-since-r3.txt shows git diff 58ab48f..HEAD is empty for abx/abx, stealth-check, skills and the design docs, and 58ab48f is the head where ../r3-verifier/integration.txt (132 PASS, 0 FAIL, exit 0) and ../r3-verifier/main-vs-branch.txt ran. |

### r2-review — code-reviewer round 2

gate: `{"gate": "fail", "stage": "issue-171-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue's proof (t_abx #171 checks) at this head"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 143a155: 604 passed, exit 0 | pass | `r2-review/pytest.txt` |
| tests-untouched diff: no merge commits since tests commit f97a3a2; first-parent commits touching abx/tests or stealth-check/t_abx.py (9c7a99b, 7b7c5e4) remove or change 0 lines | pass | `r2-review/tests-diff.txt` |
| issue's proof (t_abx #171 checks) at this head | not-exercised | Not rerun by the reviewer: git diff 58ab48f..HEAD changes no production code (../rvf1-verifier/prod-diff-since-r3.txt); ../r3-verifier/integration.txt lines 124-125 show both #171 checks PASS and 132 PASS, 0 FAIL at 58ab48f. Screen locked (screen-state.txt). |

Findings:
- **RV2-1** (blocking) Severity (a): main does better than the branch on the same reproduction. On a page with an opaque origin served over http (Content-Security-Policy: sandbox, as user-content hosts send), navigation.currentEntry is null and a same-document back (a #hash entry) keeps performance.timeOrigin, so ENTRY_JS reads the same [timeOrigin, null] after the back commits, while Chrome's currentIndex already equals `back`. The loop cannot tell a committed same-document back from a pending one and waits out the full 10 s bound. abx back prints the right url= in 11.2 s where main prints it in 1.2 s. This also contradicts the PR body and DECISIONS.md (line 1683) claim that every other case prints the same url= as main in the same time or faster. — main-vs-branch.txt rows P (main 1.17/1.19 s, branch 11.21/11.23 s, both right url=); raw repro-main.jsonl, repro-branch.jsonl and their transcripts; harness repro_opaque.py. Same result on the PR's own fake: opaque-samedoc-fake.txt, back(commit_s=0, same_doc=True, opaque=True) takes 11.018 s.

### c2-coder — coder round 5

gate: `{"gate": "pass", "stage": "issue-171-code", "round": 5, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, no focus steal, restore after new-tab click, tabs) and the prerender check", "tests-untouched diff, the branch's own commits since tests commit f97a3a2 (first-parent, no merges): 9c7a99b, 7b7c5e4 and 5cc7bda add lines only; 9f7e722 adds lines and changes two: the fake's history line (with same_doc it lists the previous entry under L's URL, as Chrome does: rf1-coder/entry-probe.jsonl samepush) and one docstring line; listed in DECISIONS.md '#171 c2 coder', the coder may not rule them", "test lines changed in the conflict resolution (git show --remerge-diff e33022b): t_abx.py ALL_CHECKS[131]/[132] -> [235]/[236] with the two names moved to the end of the list unchanged; test_back_commit.py fake answers cli.AGE_JS and cli.TRANSFER_JS (4 lines added); listed in DECISIONS.md '#171 c2 coder', the coder may not rule them"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite after `git merge origin/main` (7b34b0c into the branch, conflicts in cli.py, t_abx.py, server.py, DESIGN-abx.md and DECISIONS.md resolved keeping both sides), before the fix: 927 passed, exit 0 | pass | `c2-coder/pytest-merge.txt` |
| full unit suite (cd abx && uv run pytest -q) at the fix 51d0b06 (later commits add evidence only): 930 passed (927 + 3 new tests), exit 0 | pass | `c2-coder/pytest.txt` |
| RV2-1 fixed, tests first: the two new tests (opaque-origin #below back; a back that changes nothing the page shows) fail at e33022b at 11.07 s each, 8 others pass; at 51d0b06 all 11 pass, and each condition of the wait fails a test when removed: the URL gate, location.href, timeOrigin, the dropped-back check, the 10 s bound and the wait itself | pass | `c2-coder/mutants.txt` |
| RV2-1 on real Chrome, repro_c2.py row P (http page sent with CSP sandbox, same-page #below link, back): main 7b34b0c 1.13-1.15 s, branch e33022b 11.16-11.22 s, branch 51d0b06 1.10 s, right url= 2/2 on every tree; rows Q (opaque-origin page pushed its own URL) and F (click inside an iframe, back moves only the iframe): main 1.10-1.13 s, e33022b 11.11-11.21 s, 51d0b06 1.12-1.14 s | pass | `c2-coder/main-vs-branch.txt` |
| issue's Done-when proof at 51d0b06: t_abx.py #171 checks PASS (issue route: back 2.9 s, url=S, server GETs=2; V1: back 4.7 s, url=S, GETs=2); repro_c2.py row A url=S 2/2 in 2.82-2.86 s (main 2.86-2.87 s) | pass | `c2-coder/integration.txt` |
| integration t_abx.py at 51d0b06 (lane A, 9335/8771, screen locked): 234 PASS, 0 FAIL, 11 not exercised, exit 0; includes main's #284 back "Leave site?" hand-off (exit 3) and #235 slow back checks PASS | pass | `c2-coder/integration.txt` |
| focus/frontmost checks of t_abx.py (launch restore, no focus steal, restore after new-tab click, tabs) and the prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt NOT-EXERCISED lines 4, 193, 197, 248, 257-263. The diff does not touch chrome.py launch/focus code or restore_front. |
| main-vs-branch regression run, r3-verifier/repro_r3.py, main 7b34b0c vs branch 51d0b06, 28 runs per tree, 13 scenarios: main never prints a right url= (or has the tab on the right page) where the branch misses; V1 rows F, D, R 0/8 on main, 8/8 on the branch; every other row the same url= and exits in the same time within 0.06 s, except the recorded bound M (12 s iframe beforeunload: both print the page left, main 1.11 s, branch 11.16 s; DECISIONS.md #171) | pass | `c2-coder/regress/main-vs-branch.txt` |
| the issue's route is no slower than main: a trace of every CDP call of back shows Chrome answering the first held read at 2.03-2.04 s on every tree; back then ends 0.68-0.69 s later on main, 1.01-1.02 s later at 86fc4b9 (wait first) and 0.71 s later at 51d0b06 (settle first) | pass | `c2-coder/trace-a/summary.txt` |
| tests-untouched diff, the branch's own commits since tests commit f97a3a2 (first-parent, no merges): 9c7a99b, 7b7c5e4 and 5cc7bda add lines only; 9f7e722 adds lines and changes two: the fake's history line (with same_doc it lists the previous entry under L's URL, as Chrome does: rf1-coder/entry-probe.jsonl samepush) and one docstring line; listed in DECISIONS.md '#171 c2 coder', the coder may not rule them | not-exercised | ruling pending for the next verifier: tests-diff.txt shows the two '-' lines in 9f7e722 |
| test lines changed in the conflict resolution (git show --remerge-diff e33022b): t_abx.py ALL_CHECKS[131]/[132] -> [235]/[236] with the two names moved to the end of the list unchanged; test_back_commit.py fake answers cli.AGE_JS and cli.TRANSFER_JS (4 lines added); listed in DECISIONS.md '#171 c2 coder', the coder may not rule them | not-exercised | ruling pending for the next verifier: remerge-diff-tests.txt |
