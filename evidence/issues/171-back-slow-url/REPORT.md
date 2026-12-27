# #171 report: `abx back` reports the page it went back to, even when the page being left delays the back

**Status: ready for review after the loop 6 coder round** (`c2-coder-loop6/`). The round merged `origin/main`
(`6d416c4f`), fixed the blocking finding of the last review (RV4-1) and two of its nits (RV4-2, RV4-4), and rewrote
this report for the current head (RV4-3). The narrowed re-verify and a reviewer round have not run on this round yet.

**Goal.** `abx back` prints the `url=` of the page it went back to. If it prints the page it left, an agent that reads
`url=` (as SKILL.md says) thinks back did nothing, runs it again and goes back two pages.

**What changed** (abx code at `326d8077`).
- `abx/abx/cli.py` `cmd_back` reads `ENTRY_JS` = `[performance.timeOrigin, location.href]` before the back, then
  settles. The wait runs when the URL the back goes to differs from the URL the page shows. While the page still
  answers with that value and Chrome's current history entry still has the URL the back goes to, `back` waits up to
  10 s from the back for either to change. When one changes, `back` removes the first settle's note, which was about
  the page left, and settles again. When the 10 s pass first, `back` prints the page being left with that note and
  settles no more. A back from a tab abx could not read before the back (still loading or crashed, #334) skips the
  wait. `Run.settle` now returns the note it printed. No new CDP method, no TELLS row.
- Tests: `abx/tests/test_back_commit.py` drives the real `Run`/`cmd_back`/`Tab` on a fake Chrome and clock.
  `stealth-check/t_abx.py` gains the issue's route and the V1 case (`www/back.html`, `www/backframe.html`, the
  `nostore` route in `server.py`); their `check()` calls pass the check's name (#374).
- `DECISIONS.md` (#171 entries) and `DESIGN-abx.md` describe the new `back`.

**Proof.**
- RV4-1 is fixed. On a single-page app whose `popstate` handler puts the URL it left back with
  `history.replaceState`, the branch now prints the same `url=` as main in about the same time, three runs each with
  the reviewer's harness (`c2-coder-loop6/spa-guard-main.txt`, `c2-coder-loop6/spa-guard-branch.txt`):

  ```
  main:   RESULT replace run 1: exit 0, back 1.17s, 'url=http://127.0.0.1:8781/spaguard.html?mode=replace&step=2 title=SPA guard'
  main:   RESULT replace run 2: exit 0, back 1.12s, (same url= line)
  main:   RESULT replace run 3: exit 0, back 1.15s, (same url= line)
  branch: RESULT replace run 1: exit 0, back 1.14s, 'url=http://127.0.0.1:8781/spaguard.html?mode=replace&step=2 title=SPA guard'
  branch: RESULT replace run 2: exit 0, back 1.14s, (same url= line)
  branch: RESULT replace run 3: exit 0, back 1.15s, (same url= line)
  ```

  At `66ae3e8` the branch took 10.26-10.30 s (`review2/verdict.json`). The new unit test fails at the merge
  `e0365fc1` (`secs` 10.06, `c2-coder-loop6/red.txt`) and passes at `326d8077`.
- V1, the defect the r1 verifier found (a cross-site iframe whose `beforeunload` delays the back): main `6d416c4f`
  prints the page it went back to in 0 of 8 runs (rows F, D and R together); the branch prints it in 8 of 8, and the
  tab is there (`c2-coder-loop6/regress/main-vs-branch.txt`, columns: right url=/runs and back seconds, main then
  branch):

  ```
  | F: V1 as shipped, backframe.html (iframe beforeunload 1.5 s), slow no-store S | 0/3 | 1.12-1.13 | 3/3 | 4.64-4.69
  | D: V1 as r1 found it, bunextfr.html?bu=3000, slow no-store S | 0/3 | 1.12-1.12 | 3/3 | 6.15-6.21
  | R: V1 with a fast cacheable S, bunextfr.html?bu=1500 | 0/2 | 1.1-1.12 | 2/2 | 2.65-2.66
  | A: issue route, slow no-store S, Next page sets a cookie | 3/3 | 2.86-2.88 | 3/3 | 2.85-2.87
  | M: bound, bunextfr.html?bu=12000 (iframe beforeunload 12 s > 10 s wait), slow no-store S | 0/1 | 1.11-1.11 | 0/1 | 10.28-10.28
  ```
- The issue's own route (a slow no-store page that Chrome fetches again) prints `url=S` on both trees: main
  2.86-2.88 s, branch 2.85-2.87 s (the same file, row A). Both #171 t_abx checks pass, now called by name
  (`c2-coder-loop6/integration.txt` lines 242-243, check names shortened here):

  ```
  PASS back: to a no-store page … (#171) — click exit=0 back exit=0 (2.8s) out='ok\nurl=http://127.0.0.1:8771/back.html?nostore&tag=back171 title=Back test' server GETs=2
  PASS back: from a page whose cross-site iframe's beforeunload … (#171 V1) — back exit=0 (4.6s) out='ok\nurl=http://127.0.0.1:8771/back.html?nostore&tag=back171f title=Back test' server GETs=2
  ```
- In every other run of both regression harnesses the branch prints the same `url=` line and exits as main, at most
  0.12 s slower, except the 10 s bound, row M (`c2-coder-loop6/regress/runs-compared.txt`,
  `c2-coder-loop6/regress-c2/runs-compared.txt`). Row M: both trees print
  `url=http://127.0.0.1:8786/bunextfr.html?bu=12000&r3=1 title=BU frame next`, exits `[0, 0, 0]`, nothing on stderr;
  main takes 1.11 s and the branch 10.28 s.
- Each condition of the wait, removed alone, fails at least one unit test (`c2-coder-loop6/mutants.txt`).
- Integration at `326d8077`: 306 PASS, 0 FAIL, 20 not exercised (`c2-coder-loop6/integration.txt`). Unit: 1216
  passed at `326d8077` (`c2-coder-loop6/pytest.txt`).

**Test-line changes.** The merge `e0365fc1` changes two lines of `stealth-check/t_abx.py`: the two #171 `check()`
calls pass the check's name in place of `ALL_CHECKS[235]` and `ALL_CHECKS[236]`; conditions and details are
unchanged. The next verifier rules them in `DECISIONS.md`. Commit `87c3fe7a` adds one test, added lines only
(`c2-coder-loop6/tests-diff.txt`). Earlier changes are ruled ("Ruling: the #171 c2 fix wave changes five test lines").

**Unproven / not exercised.** The focus checks and the prerender check did not run: the screen was locked
(`c2-coder-loop6/screen-state.txt`). The diff does not touch `chrome.py` launch or focus code or the
`restore_front` flow. A dropped back caused by a download was not measured.

**Deferred and found along the way.** Not at the loop cap, so nothing is deferred. Filed in loop 4, out of scope:
#235 and #236.

**Decisions made without you.**
1. The wait stops 10 s after the back. On a timeout, back prints where the tab is, which main prints at once (row M).
2. "Chrome dropped the back" is read from `Page.getNavigationHistory`, already allowlisted and browser-side.
3. Only the issue's route and V1 are standing t_abx checks. The 204, same-URL, `#hash`, opaque-origin, iframe,
   sign-in and single-page-app paths have unit tests and real-CLI runs.
4. The issue's route uses a cookie so Chrome fetches the no-store page again; `no-store` alone is restored from the
   back/forward cache on Chrome 158.
5. Gatekeeper, loop 4: four proposals of the same slow-back defect were filed once (#235); the #164 RV1 flake went to
   #209 as a comment.
6. Loop 5: a back to an entry with the same URL skips the wait, because it prints the same url= either way.
7. Loop 5: `back` settles before it checks whether the back is still pending. Waiting first made the issue's route
   0.3 s slower than main after main's own changes (`c2-coder/trace-a/summary.txt`).
8. Loop 5 gatekeeper: the PR goes back to draft on RV4-1, and `origin/main` is not merged while a blocking finding is
   open.
9. Loop 6: the wait's history check compares the URL of Chrome's current entry with the URL the back goes to. That
   one check ends the wait for a dropped back and for RV4-1's single-page app.
10. Loop 6 merge: a back from a tab abx could not read skips the wait, so main's back in a crashed tab (#334) still
    works; the back-to-another-URL check reads the page's `location.href` because main's `previous_entry` returns
    only the previous entry.
11. Loop 6: this round's evidence is in `c2-coder-loop6/`, because `c2-coder/` holds loop 5's coder round.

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

Nits:
- **C1** The issue's defect does not reproduce on Chrome 158.0.8127.108, and its proposed fix (wait until [timeOrigin, href] moves before settling) is not shipped. The mechanism was inferred from the code: it assumed the page being left stays readable while the back is pending. In fact Chrome holds protocol messages to the page until the new document commits. A Runtime.evaluate sent when navigateToHistoryEntry answered (5 ms) got its answer at 2.03 s, and it was 'Cannot find context'. So settle's first poll waits for the commit. Main printed the previous page's url= in every back to a page Chrome fetched again (3/3 same-site, 3/3 cross-site, 2 GETs each, 3.2 s), and the new t_abx check passes on main's abx (red.txt). — pending-probe.jsonl; repro-main.jsonl; red.txt
- **C2** Deviation from the issue's Done-when route: Cache-Control: no-store alone does not exercise the case on Chrome 158, because Chrome restores a no-store page from its back/forward cache (1 GET, title '(restored)'; an unload handler, a Web Lock or a BroadcastChannel do not keep it out either). back.html's 'Next page' sets a cookie, and Chrome evicts a no-store page whose cookies changed. The check counts the server's GETs (2) to prove that back really fetched the page again. — repro-main.jsonl (control rows); probe-r0/README.txt
- **C3** Pre-existing on main and not caused by this PR. When the previous page takes over 15 s to answer, back exits 3 with 'page not responding (JS dialog open, or page hung)' after 15.6 s, a false hand-off. The held Runtime.evaluate reaches CDP.send's 15 s timeout, and Tab.read does not catch TimeoutError. It is out of scope (a different symptom, and the timeout is shared by every act), so it is returned in new_issues. — repro-main.jsonl (17 s row); repro-main.transcript.txt
- **C4** No unit test was added because no abx code changed. A fake Chrome that answers reads during a pending navigation would pin a state Chrome 158 does not produce. Comment Sicko and /deslop were not run, because this role has no subagent tool and cursor-team-kit is absent. no-comments was applied by hand: the diff's comments are the server.py usage line and the check's docstring. server.py's inline comment moved to its usage line after the integration run had started. The change is comment-only, and the code the run used is unchanged. — abx-diff.txt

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

Nits:
- **V3** Pre-existing on main, not this diff: the RV1 check flakes the same way #209 describes for V1. Its key window's 300 ms lead pad catches the previous command's last keyup in latefield2. It failed in run 1 here and passed in run 2, and the same signature is in evidence for 166, 167 and 169. #209 names only V1. — flakes.txt; integration.txt (FAIL line for #164 RV1)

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

Nits:
- **C1** Found by r1, still true, out of scope: a previous page slower than 15 s makes back exit 3 with 'page not responding (JS dialog open, or page hung)', because the read Chrome holds until the commit reaches CDP.send's 15 s timeout. Proposed as a new issue. — ../r1-coder/repro-main.jsonl (17 s row)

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

Nits:
- **C1** Carried from r1 and rf1, still true and still unfiled: a previous page slower than 15 s makes back exit 3 with 'page not responding (JS dialog open, or page hung)', because the read Chrome holds until the commit reaches CDP.send's 15 s timeout. Main does the same. Returned in new_issues for the gatekeeper. — ../r1-coder/repro-main.jsonl (17 s row)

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

Nits:
- **C1** Carried from r1/rf1/rf2, not re-run this round, main has it too: a previous page slower than 15 s makes back exit 3 with 'page not responding', because the read Chrome holds until the commit reaches CDP.send's 15 s timeout. Out of scope; returned in new_issues for the gatekeeper. — ../r1-coder/repro-main.jsonl (17 s row)

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-171-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at c477cc5: 603 passed, exit 0 | pass | `r1-review/pytest.txt` |
| tests-untouched diff: since the tests commit f97a3a2 the only commit touching abx/tests or stealth-check/t_abx.py is 9c7a99b, additions only; 0 removed or changed test lines; no merge commits (server.py's comment move in 54f8966 is ruled in DECISIONS.md) | pass | `r1-review/tests-diff.txt` |

Findings:
- **R1** (should-fix) The 10 s bound is the only thing that ends the wait when Chrome never commits and never drops the back, and no test pins it. Removing `time.monotonic() < end and` from the loop keeps all 7 new tests green, and with that mutant a back Chrome holds forever makes `abx back` hang instead of returning after 10 s. Every other condition of the fix has a test that fails without it (rf1-coder/mutants.txt); the bound does not. — bound-mutant.txt: mutant passes tests/test_back_commit.py 7/7; a probe using the PR's own `back` fixture with no commit_s/drop_s passes on HEAD (10 <= secs < 12, prints url=http://x/l) and runs past a 60 s wall timeout on the mutant

Nits:
- **R2** When the wait reaches its 10 s bound, Chrome's history still points at the previous entry (the back is pending), yet back settles and prints the page it left as a normal result. That is the issue's user impact (an agent runs back again and goes back two pages), only rarer and later. Main prints the same url= at once, so it is not a regression, and the PR records it as a tradeoff. — ../r3-verifier/main-vs-branch.txt row M: bunextfr.html?bu=12000, branch 0/1 right url= at 11.28 s, tab still on the page left; main 0/1 at 1.15 s
- **R3** REPORT.md predates the r3 verifier. It still says the rf2 runs are the coder's and 'a fresh verifier still re-checks them', and its generated tables have no r3-verifier or r1-review rows. The PR body's Verification likewise cites only coder runs. The r3 verifier's own runs (8/8 vs 0/8, 132 PASS) are the stronger proof. — ../REPORT.md line 60; ../r3-verifier/verdict.json exists with gate pass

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

Nits:
- **RV2-2** r1-review R3 is still open: REPORT.md was last written at 58ab48f. It says the rf2 runs are the coder's and 'a fresh verifier still re-checks them', cites 603 unit tests, and its tables have no r3-verifier, r1-review, rvf1 or r2-review rows. The PR body's Verification likewise cites 603 and coder runs only. — git log -1 -- REPORT.md is 58ab48f; REPORT.md line 60; pytest.txt (604 passed at 143a155)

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

Nits:
- **C2-1** Assumption, not reproduced: if Chrome starts holding the page's calls in the few milliseconds between settle's last poll on the page being left and pending()'s read, that read returns the new page once the back commits, so back prints the right url= without a second settle on it. Main prints the same url= in that case without settling the new page either. — Reasoned from the code and trace-a/summary.txt (a read sent once the navigation has started is held until the commit); not observed in 42 real-Chrome back runs at 51d0b06 (repro-after.jsonl 14, regress/branch.jsonl 28).

### r4-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "issue-171-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, tabs, no focus steal, restore after new-tab click) and the prerender check"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at cb9d23a (abx code as at the fix 51d0b06): 930 passed, exit 0 | pass | `r4-verifier/pytest.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges f97a3a2..HEAD plus git show --remerge-diff e33022b, for abx/tests and stealth-check/t_abx.py. Changed lines: 9f7e722 (the fake's same_doc history line and one docstring line) and the merge (the two #171 names moved to the end of ALL_CHECKS, indices 131/132 -> 235/236, calls after main's; 4 fake lines added). Ruled by this verifier in DECISIONS.md 'Ruling: the #171 c2 fix wave changes five test lines': accepted, no check loses a condition; indices 235/236 are the #171 names (all-checks-index.txt); the samepush probe lists a pushed same-URL entry under its own URL | pass | `r4-verifier/tests-diff.txt` |
| integration t_abx.py at cb9d23a (lane A, 9335/8771, screen locked, loadavg 3.38 4.14 5.34): 234 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `r4-verifier/integration.txt` |
| focus/frontmost checks of t_abx.py (launch restore, tabs, no focus steal, restore after new-tab click) and the prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt NOT-EXERCISED lines 4, 193, 197, 248, 257-263. The fix wave does not touch launch or focus code. |
| issue's Done-when proof: t_abx.py #171 checks PASS at cb9d23a (no-store route: back 2.9 s, url=back.html?nostore; V1: back 4.6 s, url= of the page gone back to), integration.txt lines 175-176; real CLI repro_c2.py row A on the branch: url=S 2/2 in 2.87-2.89 s | pass | `r4-verifier/integration.txt` |
| RV2-1 and the fix wave's own cases on real Chrome, repro_c2.py main 7b34b0c vs branch cb9d23a, 2 runs per row: P (CSP sandbox #below back) main 1.13 s, branch 1.11-1.15 s; Q (opaque-origin pushState same URL) main 1.11-1.14, branch 1.11-1.14; F (back moves only an iframe) main 1.10-1.16, branch 1.12-1.13; R (sign-in page sends the user on) main 1.11, branch 1.10-1.12; right url= 2/2 on both trees in every row except V (V1): main 0/2, branch 2/2. Unit: the two RV2-1 tests fail at e33022b's cli.py (11.07 s each) and all 11 pass at HEAD's | pass | `r4-verifier/c2/main-vs-branch.txt` |
| main-vs-branch regression run, r3-verifier/repro_r3.py, main 7b34b0c vs branch cb9d23a, 28 runs per tree, 13 scenarios: main never prints a right url= or has the tab on the right page where the branch misses; V1 rows F, D, R 0/8 on main, 8/8 on the branch; the only time gap above run-to-run spread is the recorded bound M (12 s iframe beforeunload: both print the page left, main 1.12 s, branch 11.13 s; DECISIONS.md #171, #236) | pass | `r4-verifier/regress/main-vs-branch.txt` |

Nits:
- **R4-1** RV2-2 is fixed for the c2 round: REPORT.md has c2-coder rows and 930 tests, and the PR body cites 930 and c2-coder files. Its Verification section still cites only coder runs; the RV2-2 fix asked it to point at verifier files, which now exist here. — gh pr view 234 body (Verification bullets cite c2-coder/ only); this folder's integration.txt, c2/main-vs-branch.txt, regress/main-vs-branch.txt

### r3-review — code-reviewer round 3

gate: `{"gate": "pass-with-fixes", "stage": "issue-171-review", "round": 3, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue's proof (t_abx.py #171 checks) and the main-vs-branch regression run at this head"], "blocking": 0, "should_fix": 2, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 40a235f: 930 passed, exit 0 | pass | `r3-review/pytest.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges f97a3a2..HEAD plus git show --remerge-diff e33022b, for abx/tests and stealth-check/t_abx.py. The only removed or changed lines are 9f7e722 (fake's docstring line and same_doc history line) and the merge's ALL_CHECKS 131/132 -> 235/236 move; both are ruled in DECISIONS.md 'Ruling: the #171 c2 fix wave changes five test lines' (r4 verifier). Nothing changed since that ruling | pass | `r3-review/tests-diff.txt` |
| issue's proof (t_abx.py #171 checks) and the main-vs-branch regression run at this head | not-exercised | Not rerun by the reviewer: since cb9d23a, where the r4 verifier ran both, only DECISIONS.md and evidence changed (prod-diff-since-r4.txt). ../r4-verifier/integration.txt lines 175-176 PASS, 234 PASS 0 FAIL; ../r4-verifier/regress/main-vs-branch.txt and c2/main-vs-branch.txt. Screen locked (screen-state.txt). |

Findings:
- **RV3-1** (should-fix) When the back waits, the first settle ran on the page being left, and the note it appended stays in the output beside the url= of the page gone back to. From a page with a carousel (settle returns 'cycling') whose cross-site iframe holds the back, abx back prints 'settle: cycling text (carousel or loading animation); if content is missing, abx wait --text ...' and then url= of a static page. The note describes the page left, so an agent follows a wrong hint and runs abx wait on a page that has nothing missing. Main prints the page left (the V1 defect), so main is not better here and this is not Severity (a). — Real Chrome, local pages: carousel-branch.txt (branch, 3 runs: url=back.html?nostore 3/3, the cycling line in runs 1 and 2, back 6.1-6.2 s) vs carousel-main.txt (main 7b34b0c: url=backcarousel.html, the page left, 3/3); harness repro_carousel.py; screen-state.txt, loadavg.txt. The same on the unit tests' fake Chrome: never-calm.txt, test_cycling_page_left_then_back_commits_late (branch: cycling line + url=http://x/s).
- **RV3-2** (should-fix) When the first settle times out (10 s on a page whose text never calms) and the back is still pending, end has passed, so the loop does not run, and the second settle runs on the same page for another 10 s. abx back then takes 20.6 s and prints 'settle: timeout' twice; main takes 10.3 s and prints it once, with the same url= (the page left). This exceeds the bound DESIGN-abx.md and decision 1 state ('max 10 s from the back'). It also makes the recorded bound M about 1 s longer than it needs to be: after the 10 s wait runs out, the second settle re-reads the page that is still being left. Not Severity (a) as written only because decision 1 in REPORT.md accepts a slower timeout path where both trees print the same url=; the orchestrator may rule otherwise. Reproduced on the unit tests' fake Chrome (real Run/cmd_back/Tab/settle code), not on real Chrome: it needs a page that never calms plus a back held more than 10 s. — never-calm.txt, test_never_calm_page_back_never_commits: branch lines ['settle: timeout', 'settle: timeout', 'url=http://x/l title=Page L'] in 20.56 s; main 7b34b0c (git archive into a scratch folder, same fake) ['settle: timeout', 'url=http://x/l title=Page L'] in 10.28 s. Harness repro_never_calm.py.

Nits:
- **RV3-3** pending() folds in new_url, so it answers False for a same-URL back that is still pending; the name says something the code does not. pending() is also called twice back to back (the if and the first while test), each a world read plus a history read. — cli.py:874 'return (new_url and await self.tab.read(ENTRY_JS, None, 0) == left'; cli.py:879-880
- **RV3-4** The ENTRY_JS comment's second clause does not parse on a first read: 'and the document when it leaves it, also where the new document is at the URL left'. — cli.py:24-25
- **RV3-5** REPORT.md still says the narrowed re-verify and a reviewer round have not run and that the test-line changes await a ruling; the PR body also says 'ruling pending'. The r4 verifier ran and ruled them (r4-verifier/verdict.json; DECISIONS.md 'Ruling: the #171 c2 fix wave changes five test lines'). R4-1 (PR Verification cites coder files only) is still open as well. — REPORT.md line 5 'The narrowed re-verify and a reviewer round have not run on this wave yet.'; line 45 'Test lines changed, ruling pending.'; gh pr view 234 body Tradeoffs bullet 2

### rvf1-coder-loop5 — coder round 5

gate: `{"gate": "pass", "stage": "issue-171-code", "round": 5, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, tabs, no focus steal, restore after new-tab click) and the prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 20b3d15 (abx code final for this wave): 933 passed (930 + 3 new), exit 0 | pass | `rvf1-coder-loop5/pytest.txt` |
| tests-untouched diff: git diff f53456b..20b3d15 -- abx/tests stealth-check/t_abx.py adds 66 lines to test_back_commit.py (three tests and one import) and removes or changes 0; earlier test-line changes are ruled in DECISIONS.md 'Ruling: the #171 c2 fix wave changes five test lines' | pass | `rvf1-coder-loop5/tests-diff.txt` |
| integration t_abx.py at 20b3d15 (lane A ports 9335/8771, ABX_IT_BASE=$TMPDIR/abx-it-171, screen locked, loadavg 5.13 4.81 5.24): 234 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `rvf1-coder-loop5/integration.txt` |
| issue's Done-when proof: both #171 t_abx.py checks PASS at 20b3d15 (integration.txt line 175: back to the 2 s no-store page Chrome fetches again prints url=back.html?nostore in 2.9 s, server GETs=2; line 176: V1, back 4.7 s, prints the url= of the page gone back to) | pass | `rvf1-coder-loop5/integration.txt` |
| focus/frontmost checks of t_abx.py (launch restore, tabs, no focus steal, restore after new-tab click) and the prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; the NOT EXERCISED lines in integration.txt. This wave does not touch launch or focus code. |
| main-vs-branch regression run, r3-verifier/repro_r3.py unchanged, main 7b34b0c vs branch 20b3d15, 28 runs per tree, 13 scenarios, same session: the branch prints the right url= and has the tab there at least as often as main in every row (V1 rows F, D, R: main 0/8, branch 8/8); row A (the issue's route) main 2.85-2.87 s, branch 2.86-2.88 s; row M (the 10 s bound) 10.24 s, down from 11.13 s at 51d0b06 (r4 verifier); in rows A, B and G to N the branch's slowest run is at most 0.01 s slower than main's; F, D and R take longer because the branch waits for the back to commit (main prints the page left there) | pass | `rvf1-coder-loop5/regress/main-vs-branch.txt` |
| RV3-1 on real Chrome, the reviewer's harness r3-review/repro_carousel.py unchanged, at 20b3d15: back from the carousel prints url=back.html?nostore (the page gone back to) with no 'settle: cycling' line in 3/3 runs, 6.13-6.17 s; the r3 review saw the line in 2/3 runs on the branch at 51d0b06, and main prints the page left 3/3 | pass | `rvf1-coder-loop5/carousel-branch.txt` |
| RV3-2 on the unit tests' fake Chrome, the reviewer's harness r3-review/repro_never_calm.py unchanged, at 20b3d15: never-calm page, back never commits: ['settle: timeout', 'url=http://x/l title=Page L'] in 10.29 s (main 10.28 s with the same lines; 51d0b06 20.56 s with two timeout lines) | pass | `rvf1-coder-loop5/never-calm.txt` |

### rvf1-verifier-loop5 — verifier round 5

gate: `{"gate": "pass", "stage": "issue-171-verify", "round": 5, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, tabs, no focus steal, restore after new-tab click) and the prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RV3-1 fixed on real Chrome, reviewer harness r3-review/repro_carousel.py unchanged, at HEAD bf3fd79 (abx code 20b3d15): back from the carousel prints url=back.html?nostore (the page gone back to) with no 'settle: cycling' line in 3/3 runs, 6.15-6.20 s, exit 0 | pass | `rvf1-verifier-loop5/carousel-branch.txt` |
| RV3-1 mechanism exercised on real Chrome: a copy of the reviewer harness that runs back through settle_trace.py (wraps Run.settle, prints each return value to stderr). In 2/5 runs the first settle returned the 'settle: cycling ...' note (at 1.28 s and 1.88 s), the back committed, the second settle returned None at 6.00 s, and stdout had url=back.html?nostore with no cycling line. In the other 3/5 the first settle returned None (no note to remove). 5/5 print the page gone back to | pass | `rvf1-verifier-loop5/carousel-branch-traced.txt` |
| RV3-2 fixed on the unit tests' fake Chrome, reviewer harness r3-review/repro_never_calm.py unchanged: never-calm page whose back never commits prints ['settle: timeout', 'url=http://x/l title=Page L'] in 10.29 s on the branch; main 7b34b0c prints the same lines in 10.28 s (the r3 review saw 20.56 s and two timeout lines at 51d0b06). The carousel case of the same harness prints ['url=http://x/s title=Page S'] with no note | pass | `rvf1-verifier-loop5/never-calm.txt` |
| the fix wave's three tests decide the fix: with tests at HEAD and abx code from git archive, 51d0b06 (before the wave) fails the RV3-1 and RV3-2 tests (2 failed, 12 passed), 7577dcf (the reviewer's del self.lines[n:]) fails the dialog-line test (1 failed, 13 passed), 20b3d15 passes 14/14 | pass | `rvf1-verifier-loop5/red-check.txt` |
| full unit suite (cd abx && uv run pytest -q) at HEAD bf3fd79: 933 passed, exit 0 | pass | `rvf1-verifier-loop5/pytest.txt` |
| integration t_abx.py at HEAD bf3fd79 (CDP 9335, web 8771, ABX_IT_BASE=$TMPDIR/abx-it-171v; screen locked; loadavg 7.02 6.70 6.39 at start): 234 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `rvf1-verifier-loop5/integration.txt` |
| issue's Done-when proof: both #171 checks PASS in this integration run (line 175: back to the 2 s no-store page prints url=back.html?nostore&tag=back171 in 2.9 s, server GETs=2; line 176: V1, cross-site iframe beforeunload 1.5 s, back 4.7 s prints the url= of the page gone back to) | pass | `rvf1-verifier-loop5/integration.txt` |
| main-vs-branch regression run, r3-verifier/repro_r3.py unchanged, main 7b34b0c vs branch abx 20b3d15, 28 runs per tree, 13 scenarios, same session, screen locked: the branch prints the right url= and has the tab there at least as often as main in every row (V1 rows F, D, R: main 0/8, branch 8/8). Row A (the issue's route) main 2.86-2.91 s, branch 2.82-2.88 s. Row M (iframe beforeunload 12 s, past the bound) branch 10.21 s, printing the page left as main does, so the 10 s bound from the back holds. Rows F, D, R take longer on the branch because it waits for the back to commit. Row G (exit 3, Leave site? dismissed) branch 1.56-1.79 s vs main 1.61-1.63 s, inside the 1.68-1.79 s main spread the coder's run saw | pass | `rvf1-verifier-loop5/regress/main-vs-branch.txt` |
| tests-untouched diff for the fix wave f53456bb..bf3fd79: no merge commits; two test commits (201a908d, f8632a13) add 66 lines to abx/tests/test_back_commit.py and remove or change 0, so no ruling is needed; earlier test-line changes are ruled in DECISIONS.md | pass | `rvf1-verifier-loop5/tests-diff.txt` |
| no new CDP method or allowlist change in the fix wave: cli.py diff names only Page.getNavigationHistory and Page.navigateToHistoryEntry, both already used by cmd_back before the wave; abx/tests/test_allowlist.py and TELLS.md untouched | pass | `rvf1-verifier-loop5/prod-diff.txt` |
| focus/frontmost checks of t_abx.py (launch restore, tabs, no focus steal, restore after new-tab click) and the prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; the 11 NOT-EXERCISED lines in integration.txt. The fix wave does not touch launch or focus code (prod-diff.txt). |

### review2 — code-reviewer round 4

gate: `{"gate": "fail", "stage": "issue-171-review", "round": 4, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["issue's Done-when proof (t_abx.py #171 checks) and the main-vs-branch regression run at this head"], "blocking": 1, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at HEAD 66ae3e8: 933 passed, exit 0 | pass | `review2/pytest.txt` |
| tests-untouched diff since the r3 review (f53456bb..HEAD, no merge commits): 66 lines added to abx/tests/test_back_commit.py, 0 removed or changed; earlier test-line changes are ruled in DECISIONS.md 'Ruling: the #171 c2 fix wave changes five test lines' | pass | `review2/tests-diff.txt` |
| issue's Done-when proof (t_abx.py #171 checks) and the main-vs-branch regression run at this head | not-exercised | Not rerun by the reviewer: nothing outside evidence/ changed since bf3fd79 (prod-diff-since-verifier.txt), where the rvf1 verifier ran both: ../rvf1-verifier-loop5/integration.txt (234 PASS, 0 FAIL, both #171 checks PASS) and ../rvf1-verifier-loop5/regress/main-vs-branch.txt. Screen locked (screen-state.txt). |

Findings:
- **RV4-1** (blocking) Severity (a): main does better on the same reproduction. A single-page app whose router cancels the back and puts the URL it left back with history.replaceState in its popstate handler (a leave guard; Angular's router restores the URL this way when a guard cancels a popstate navigation, inferred, not checked against Angular) makes abx back wait out the full 10 s. The back commits in the same document at once, so timeOrigin stays; replaceState puts location.href back to the URL left; Chrome's history index stays at the entry the back moved to. pending() reads exactly those two signals, so it holds until the 10 s bound. Both trees print the same url=, main in 1.11-1.20 s, the branch in 10.26-10.30 s, 3 of 3 runs each. The control that re-pushes with pushState (history index moves forward again) takes 1.11-1.16 s on both. This is the same class as RV2-1, which loop 4 held as blocking. — Real Chrome, local page, real CLI: spa-guard-main.txt (merge-base tree via git archive of origin/main d5b01e1, abx/abx identical to 7b34b0c) RESULT replace runs 1-3: 1.11 s, 1.12 s, 1.20 s; spa-guard-branch.txt (HEAD 66ae3e8) RESULT replace runs 1-3: 10.30 s, 10.28 s, 10.26 s; both print url=http://127.0.0.1:8781/spaguard.html?mode=replace&step=2. Harness repro_spa_guard.py (spaguard.html inline); screen-state.txt (locked), loadavg.txt.

Nits:
- **RV4-2** RV3-4 is still open: the ENTRY_JS comment's second clause ('and the document when it leaves it, also where the new document is at the URL left') does not parse on a first read. — cli.py:24-25 unchanged since the r3 review
- **RV4-3** RV3-5 is still open and now further out of date. REPORT.md and the PR body describe 51d0b06: '930 passed', '11 tests', row M at 11.16 s, 'The narrowed re-verify and a reviewer round have not run', 'Test lines changed, ruling pending', and Verification cites coder files only. At 66ae3e8 the suite has 933 tests, row M takes 10.21 s, the ruling is in DECISIONS.md, and the rvf1 verifier's files exist. — REPORT.md line 5 ('have not run on this wave yet'), line 16 ('11 tests'), line 30 ('Integration at `51d0b06`'), line 31 ('Unit: 930 passed'), line 40 ('Test lines changed, ruling pending'), lines 210-211 (table rows 'ruling pending for the next verifier'); gh pr view 234 body; ../rvf1-verifier-loop5/verdict.json
- **RV4-4** Merging origin/main (d5b01e1, #363's settings checks) conflicts in t_abx.py and DECISIONS.md. Both sides append two ALL_CHECKS entries, so keeping both moves this PR's checks from 235/236 to 237/238 and changes the ALL_CHECKS[235]/[236] lines in check_back_refetched and check_back_slow_frame: a changed test line in a conflict resolution, which the merge round must rule in DECISIONS.md. — merge-origin-main.txt (git merge-tree: CONFLICT in DECISIONS.md and stealth-check/t_abx.py, with the hunks)

### c2-coder-loop6 — coder round 6

gate: `{"gate": "pass", "stage": "issue-171-code", "round": 6, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, tabs journey, no focus steal, restore after new-tab click) and the prerender check"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite after `git merge origin/main` (6d416c4f into the branch as e0365fc1; conflicts in cli.py, t_abx.py, DESIGN-abx.md and DECISIONS.md resolved keeping both sides), before the RV4-1 fix: 1215 passed, exit 0 | pass | `c2-coder-loop6/pytest-merge.txt` |
| full unit suite (cd abx && uv run pytest -q -n 12) at the fix 326d8077: 1216 passed (1215 + the RV4-1 test), exit 0 | pass | `c2-coder-loop6/pytest.txt` |
| RV4-1 tests first: the new single-page-app test fails at e0365fc1 (back took 10.06 s, limit 1.5 s; 14 others pass) and passes at 326d8077 (15 passed); each condition of the wait removed alone fails at least one test, and the merge's entry-id comparison fails the new test | pass | `c2-coder-loop6/mutants.txt` |
| tests-untouched diff for this round: commit 87c3fe7a adds 17 lines to test_back_commit.py and changes none; the merge's remerge diff (git show --remerge-diff e0365fc1) keeps both sides of ALL_CHECKS and run_checks and changes two t_abx.py lines (check(ALL_CHECKS[235], ...) and check(ALL_CHECKS[236], ...) now pass the check's name, conditions unchanged), listed in DECISIONS.md '#171 loop 6 coder' for the next verifier's ruling | pass | `c2-coder-loop6/tests-diff.txt` |
| integration t_abx.py at 326d8077 (lane ports 9335/8771, ABX_IT_BASE=$TMPDIR/abx-it-171, screen locked, loadavg 5.95 7.86 8.16): 306 PASS, 0 FAIL, 20 not exercised, exit 0 | pass | `c2-coder-loop6/integration.txt` |
| issue's Done-when proof: both #171 t_abx.py checks PASS at 326d8077, now called by name (integration.txt line 242: back to the 2 s no-store page Chrome fetches again prints url=back.html?nostore&tag=back171 in 2.8 s; line 243: V1, back 4.6 s, prints the url= of the page gone back to) | pass | `c2-coder-loop6/integration.txt` |
| RV4-1 on real Chrome, the reviewer's harness review2/repro_spa_guard.py unchanged, main 6d416c4f vs branch 326d8077, 3 runs per tree: replace rows main 1.17/1.12/1.15 s, branch 1.14/1.14/1.15 s, all exit 0 with url=http://127.0.0.1:8781/spaguard.html?mode=replace&step=2 title=SPA guard; pushguard control main 1.15-1.16 s, branch 1.15-1.17 s | pass | `c2-coder-loop6/spa-guard-branch.txt` |
| main-vs-branch regression run, r3-verifier/repro_r3.py via regress_r3.py (www-extra pages read from the raw folder), main 6d416c4f vs branch 326d8077, 28 runs per tree, 13 scenarios: V1 rows F, D, R main 0/8 right url=, branch 8/8 with the tab there; every other run prints the same url= line and exits on both trees, the branch at most 0.12 s slower, except row M (10 s bound): same url= line, exits [0, 0, 0] and empty stderr on both, main 1.11 s, branch 10.28 s | pass | `c2-coder-loop6/regress/runs-compared.txt` |
| main-vs-branch run of c2-coder/repro_c2.py rows H, P, Q, F, R (normal #hash, opaque-origin #hash, opaque-origin same-URL push, iframe-only back, sign-in redirect), 2 runs each per tree: same url= line and exits in every run, the branch at most 0.02 s slower | pass | `c2-coder-loop6/regress-c2/runs-compared.txt` |
| focus/frontmost checks of t_abx.py (launch restore, tabs journey, no focus steal, restore after new-tab click) and the prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; 20 NOT-EXERCISED lines in integration.txt. This round does not touch launch or focus code. |

Nits:
- **C6-1** The kickoff named c2-coder/ for this round's evidence; c2-coder/ already holds loop 5's coder round (its verdict.json and files cited in DECISIONS.md), so this round writes to c2-coder-loop6/, as loop 5 used rvf1-coder-loop5/. — ../c2-coder/verdict.json (round 5)
- **C6-2** Skipped in Claude Code: the Comment Sicko spawn of the no-comments skill. This session has no Agent tool. The round adds no inline comment; it rewords the ENTRY_JS comment (RV4-2) and the cmd_back docstring. — 
