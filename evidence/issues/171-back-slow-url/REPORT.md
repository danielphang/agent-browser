# #171 report: `abx back` reports the page it went back to, even when the page being left delays the back

**Goal.** `abx back` prints the `url=` of the page it went back to. If it prints the page it left, an agent that reads
`url=` (as SKILL.md says) thinks back did nothing, runs it again and goes back two pages.

**Result.** The defect is real on Chrome 158. The issue's route alone does not show it, but r1-verifier V1 found a
route that does. Chrome answers `Page.navigateToHistoryEntry` when it takes the back. Then it waits for every frame's
`beforeunload` before it starts the navigation. A cross-site iframe runs that handler in its own process, so the page
being left keeps answering, calm and `complete`, and settle stopped on it. With a 1.5 s or 3 s iframe handler, main
printed the page it left in 6/6 runs (`rf1-coder/repro-iframe-before.jsonl`). With the fix the same reproduction is
right in 9/9 runs, the 0 ms control included (`rf1-coder/repro-iframe-after.jsonl`). Real CLI, the r2 verifier's
`repro_r2.py` run to the end on both trees in fix wave 2, 3 runs per case (`rf2-coder/main-vs-branch.txt`):

| case | main 826c34a | branch da14a2e |
|---|---|---|
| V1: backframe.html (cross-site iframe `beforeunload` 1.5 s), slow no-store S | 0/3, 1.16 s, prints the page it left | 3/3, 4.7 s |
| V1 at 3 s: bunextfr.html?bu=3000, slow no-store S | 0/3, 1.14-1.18 s, prints the page it left | 3/3, 6.2 s |
| the issue's route: slow no-store S, "Next page" sets a cookie | 3/3, 3.19-3.22 s | 3/3, 3.20-3.21 s |
| "Leave site?" dismissed (Chrome drops the back) | 3/3, 2.27-2.40 s | 3/3, 2.02-2.50 s (the dialog pause is random) |
| same document, entry pushed with the same URL | 3/3, 1.2 s | 3/3, 1.2 s |
| same document, `#hash` | 3/3, 1.2 s | 3/3, 1.2 s |
| back/forward cache | 3/3, 1.48-1.50 s | 3/3, 1.19 s |
| the previous entry now answers 204 (Chrome drops the back) | 3/3, 1.18-1.19 s | 3/3, 1.19 s |
| back from an opaque-origin (data:) page | 3/3, 1.45-1.50 s | 3/3, 1.19-1.20 s |
| iframe `beforeunload` 12 s, past the 10 s bound (1 run) | 0/1, 1.15 s, prints the page it left | 0/1, 11.29 s, the same url= |

The verifier's main-frame `beforeunload` (0, 1.5, 3 s) and slow-body cases also match main (`rf1-coder/main-vs-branch-v.txt`).

**What changed.**
- `abx/abx/cli.py` `cmd_back` reads `[performance.timeOrigin, navigation.currentEntry.key]` before the back. Then,
  for at most 10 s, it waits while the page still answers with that value and Chrome's history still points at the
  previous entry. Then it settles as before. When Chrome drops the back ("Leave site?" dismissed), its history points
  at the page being left again, and the wait ends. The entry key covers a same-document back to an entry with the
  same URL. timeOrigin covers opaque-origin pages, where the key is null. A read that fails (the document went away)
  also ends the wait. All of these signals were measured first (`rf1-coder/entry-probe.jsonl`,
  `rf1-coder/entry-probe-opaque.jsonl`). The diff is 15 lines added and 1 removed. It adds no CDP method and changes no
  TELLS row.
- Tests, commit 9c7a99b, additions only: `abx/tests/test_back_commit.py` runs the real `Run`/`cmd_back` and `Tab` on
  a fake Chrome and clock. It was red before the fix (`rf1-coder/red.txt`). Each of the fix's conditions has a test
  that fails when that condition is removed (`rf1-coder/mutants.txt`). `stealth-check/t_abx.py` gains the V1 check
  with `www/backframe.html`.
- `DECISIONS.md`: the #171 entry is rewritten, and fix wave 2 adds the 204, opaque-origin and bound measurements.
  The r1 claim that settle "never reads the old page" was wrong (V2): Chrome starts holding messages when the
  navigation starts, which is after `beforeunload`. `DESIGN-abx.md` describes the new `back`.

**Decisions made without you.**
1. The wait stops after 10 s. On a timeout, `back` settles and prints where the tab is, which is what main does at once.
   With a 12 s iframe `beforeunload` that costs 10.1 s and prints the same url= as main (last row above).
2. "Chrome dropped the back" is read from `Page.getNavigationHistory`, which is already allowed and browser-side. It
   was measured for "Leave site?" dismissed and for a previous entry that now answers 204. A download was not
   measured.
3. Only the V1 case was added to t_abx. The "Leave site?", same-URL-entry, 204 and opaque-origin paths have unit tests
   or the real-CLI runs above, not standing integration checks.
4. Kept from r1: the issue's route uses a cookie so that Chrome fetches the no-store page again. `no-store` alone is
   restored from the back/forward cache on Chrome 158.

**Verify round 2 did not finish.** Its run stopped after 7 of 28 main rows, with no branch run, no integration run and
no verdict (`rf2-coder/r2-incomplete-repro.txt`). Fix wave 2 changed no code. It ran that round's harness to the end
on both trees, the unit suite (603 passed) and the integration run (132 PASS, 0 FAIL, both #171 checks pass;
`rf2-coder/integration.txt`). These are the coder's runs, so a fresh verifier still re-checks them.

**Unproven / not exercised.** The focus checks did not run because the screen was locked (`rf2-coder/screen-state.txt`).
Only Chrome 158 was measured.

**Found along the way (not this PR).** A previous page slower than 15 s makes `back` exit 3 with "page not
responding". The read Chrome holds until the commit reaches `CDP.send`'s 15 s timeout (`r1-coder/repro-main.jsonl`,
17 s row). It is proposed as a new issue. The #209 flake (#164 V1) failed once in rf1's two integration runs
(`rf1-coder/flakes.txt`) and did not fail in rf2's run.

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
