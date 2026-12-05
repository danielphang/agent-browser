# Issue #1: settle times out on carousel pages (REPORT)

**Outcome: merged by the gatekeeper (burn-down loop 3).** Last verifier gate (rH2-verifier): `pass`. Last reviewer
gate (r1-review, loop 3): `pass` with 4 nits. No blocking or should-fix finding is open and no check failed. The
loop cap was not reached.

## What changed
- `abx/abx/page.py` `Tab.settle`: main's stop rule is kept unchanged and one rule is added. A poll is *calm* when
  either (1) `[href, innerText.length, readyState]` equals the previous poll (main's rule), or (2) the whole poll
  `[href, length, readyState, 32-bit text hash]` was already seen in this settle (a carousel cycling through text
  it has shown). Settle finishes after 2 calm polls in a row on a complete document; `nav_s`, `max_s` and the
  mid-navigation reset are as on main. It returns `True` when main's rule alone would have stopped, and
  `"cycling"` when only rule 2 stopped it. The hash is computed in the existing isolated-world poll, so no CDP
  method was added.
- `abx/abx/cli.py`: on `"cycling"` the act prints `settle: cycling text (carousel or loading animation); if content
  is missing, abx wait --text "<expected>"` and never prints `settle: timeout` as well.
- Because rule 2 is only added, no page can settle later than on main (Property 1 in `design.md`). A 2000-sequence
  differential test against a copy of main's rule pins this (`abx/tests/test_settle.py`).
- Tests: `abx/tests/test_settle.py` (+348 lines, nothing removed), a carousel check in `stealth-check/t_abx.py`,
  `stealth-check/www/carousel.html` and `ticker.html`. Docs: `DECISIONS.md` ("Settle tolerates rotating text"),
  `DESIGN-abx.md`, `skills/browser/SKILL.md`.
- Loops 1 and 2 tried three rules that each *replaced* main's rule, and each lost a page class main handled
  (streams, re-renders, invisible nodes, fast same-length tickers). Loop 3 began with a tier-high design note
  (`design.md`), which a fresh design review accepted with amendments A1 to A3 (`design-review.md`,
  `r4-design-review/`), before any code was written.

## Proof
- **Issue page, real throwaway Chrome:** `carousel.html` open 2.11 s / click 2.62 s on the branch (`settle:
  cycling`), compared with main's 20.33 s / 10.85 s `settle: timeout` (`rH2-verifier/regression_table.txt` row 1).
- **Main vs branch, 30 cases in the same order** (`rH2-verifier/regression_table.txt`, raw `regression.jsonl`):
  every page main settled fast (streams, refilter, hidden nodes, tenths clock, viewers, ticker, slow.html, static)
  takes the same time on the branch, within 0.13 s, and still has its marker. Main does better only on the recorded
  trade-off rows (8a dots, 8b blink, 8c carousel-spa, carousel-nav "Go late"), and each of them prints `settle:
  cycling`. The one "branch slower" row, stream-carousel.html, is main returning mid-stream without the final
  marker while the branch waits for it.
- **Integration** `t_abx.py` on the final code (22f2944; later commits add evidence and docs only): 70 PASS,
  0 FAIL. This includes the carousel check and **all 3 focus checks**: frontmost restored after launch, no focus
  steal (1215 samples), and frontmost restored after a new-tab click. The screen was unlocked and the frontmost
  app was Chrome (`rH2-verifier/integration.txt`, `screen-state.txt`).
- **Unit suite**: 278 passed (`rH2-verifier/pytest.txt`, `r1-review/pytest.txt`). After the rebase it was re-run
  and saved as `rebased-tests.txt`.
- **Tests untouched** since the loop-3 tests commit 735c901, and no test line was removed or changed compared with
  main (`r1-review/tests-diff.txt`). The one test change from the rebase (renumbering in `t_abx.py`) was ruled
  *accepted* by the loop-3 r1 verifier in `DECISIONS.md`.
- **No new CDP method**: `test_allowlist.py` and `TELLS.md` are unchanged (`r1-review/review-greps.txt`,
  `rH-verifier/cdp-methods.txt`).
- The gatekeeper spot-checked the raw files `rH2-verifier/regression_table.txt`, `integration.txt` (70 PASS, focus
  lines 4/73/76) and `screen-state.txt` (Chrome frontmost), plus `r1-review/tests-diff.txt` and `pytest.txt`.
  Each says what its verdict claims. All gates are in `gates.txt`.

## Unproven / not exercised
- Real site (baylandsgolflinks.com): no real sites were allowed in this loop. Updating its site note waits for the
  next acceptance run there (#137).
- The reviewer did not run the integration test itself (its role is read-only). It cites the verifier's run on the
  same code.

## Deferred / follow-ups
- **#136**: a carousel plus a ticking clock (carousel-clock.html) still times out at 20.3 s, the same as main.
  This is design row 9 / review A3 and is not a regression.
- **#137**: the site note `skills/browser/sites/baylandsgolflinks.com.md` still says `settle: timeout` (RV-2 / V-3).
- Open nits not filed: V-2 (the hash adds about 17 ms of page time per poll on a 3 MB text page, against about
  1.5 ms on main; under the 50 ms long-task line, same single `Runtime.evaluate`), and RV-3 (imports in the middle
  of `test_settle.py`; moving them is a test-line change). The gatekeeper fixed RV-1 (this report) and RV-4 (a
  blank line in DECISIONS.md).

## Decisions made without the user
- Accepted trade-off (design row 8, accepted by the design review): text that animates in place as its only sign
  of loading, a carousel page whose results arrive later in one batch, a pause in a stream on a carousel page, and a
  script navigation more than 1.5 s after a click on a carousel page can all settle before the content or new page
  arrives. Each of these is reported as `settle: cycling` (never as plain success), and the backstop is
  `abx wait --text` (DECISIONS.md "Settle tolerates rotating text"; `rH2-verifier/v1_backstop.txt`).
- Merged without a real-site acceptance run, because none was allowed in this loop. Undo: revert the #1 squash
  commit.

## Checks by round (generated by report.py)

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-1-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (3)", "real site baylandsgolflinks.com settles fast"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: new unit tests fail on the old settle (5 fail: carousel timeouts at 10.2 s) | pass | `r1-coder/red.txt` |
| red: integration repro before fix - carousel open 20.5 s, click 10.9 s, both settle: timeout | pass | `r1-coder/integration-red.txt` |
| unit suite green after fix (120 passed, incl. test_allowlist) | pass | `r1-coder/pytest.txt` |
| integration: carousel open 1.7 s, click 2.1 s, no settle: timeout | pass | `r1-coder/integration.txt` |
| integration: slow.html progressive settle + delayed render (SPA) checks still pass | pass | `r1-coder/integration.txt` |
| no test file changed after the tests commit 93c0a1a | pass | `r1-coder/tests-diff.txt` |
| integration focus checks (3) | not-exercised | integration.txt: screen locked (frontmost=com.apple.loginwindow); unrelated to settle |
| real site baylandsgolflinks.com settles fast | not-exercised | no real sites in this loop; needs an acceptance run |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-1-verify", "round": 1, "role": "verifier", "failed_checks": ["text streamed into one element (stream.html): branch returns at 1.70 s with partial text 'w1..w8'; base waited and had STREAM-COMPLETE", "carousel swapping slide markup (element count oscillates, carousel-markup.html) settles fast"], "not_exercised": ["integration focus checks (3)", "real site baylandsgolflinks.com"], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run by verifier: 120 passed (incl. test_allowlist, test_settle) | pass | `r1-verifier/pytest.txt` |
| tests untouched since tests commit 93c0a1a (abx/tests, t_abx.py, stealth-check/www) | pass | `r1-verifier/tests-diff.txt` |
| integration re-run: carousel open 1.7 s, click 2.2 s, no settle: timeout; slow.html + delayed render still pass; all stealth probe checks pass | pass | `r1-verifier/integration.txt` |
| proof, branch vs base on the issue page carousel.html: base open 20.56 s settle: timeout -> branch 1.73 s no timeout | pass | `r1-verifier/settle_repro.txt` |
| carousel rotating by moving nodes (carousel-clone.html) settles fast: 1.12 s | pass | `r1-verifier/settle_repro.txt` |
| progressive slow.html still waits for completion on branch (3.54 s, 'Slow ready' in text) | pass | `r1-verifier/settle_repro.jsonl` |
| text streamed into one element (stream.html): branch returns at 1.70 s with partial text 'w1..w8'; base waited and had STREAM-COMPLETE | fail | `r1-verifier/settle_repro.jsonl` |
| carousel swapping slide markup (element count oscillates, carousel-markup.html) settles fast | fail | `r1-verifier/settle_repro.jsonl` |
| integration focus checks (3) | not-exercised | integration.txt: screen locked (frontmost=com.apple.loginwindow); unrelated to settle |
| real site baylandsgolflinks.com | not-exercised | no real sites in this loop; whether its carousel adds/removes nodes is unproven |

Findings:
- **V1** (should-fix) Regression not covered by the DECISIONS trade-off: content that grows monotonically inside existing elements (an answer/log/description streamed into one node) now settles after ~1.2 s mid-stream, because element count is stable while text keeps growing. abx open returned in 1.70 s with 'Answer: w1 .. w8'; base abx waited (9.31 s) and returned the complete text with STREAM-COMPLETE. An agent snapshots/reads half a result with no 'settle: timeout' hint. — settle_repro.jsonl (rows impl=branch/base url=stream.html), page pages/stream.html, driver settle_repro.py, run log settle_repro.txt
- **V2** (should-fix) The issue's expected behaviour ('a page whose only changes are a carousel/ticker settles within ~1-2 s') is met only for carousels that swap text in place. A carousel that swaps slide markup (slides with 0/1/2 child elements) still times out: branch open 20.25 s with settle: timeout, same as base 20.23 s. The coder's probe page uses the one pattern the fix handles; DECISIONS lists this as unproven. — settle_repro.jsonl (url=carousel-markup.html, both impls settle_timeout=true), page pages/carousel-markup.html

### r2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-1-coder", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (3)", "real site carousel settles fast"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: new unit tests fail on the r1 settle (V1 stream settles at 1.5 s; V2 markup carousel times out at 10.2 s) | pass | `r2-coder/red.txt` |
| unit suite green after fix (122 passed, incl. test_allowlist) | pass | `r2-coder/pytest.txt` |
| V1 real Chrome: stream.html waits for STREAM-COMPLETE (branch 9.0 s, marker present; base 5.98 s) | pass | `r2-coder/settle_repro.txt` |
| V2 real Chrome: carousel-markup.html settles in 2.02 s, no settle: timeout (base 20.24 s timeout) | pass | `r2-coder/settle_repro.txt` |
| issue carousel.html still fast (1.72 s), carousel-clone 1.11 s, slow.html still waits (3.53 s, Slow ready present) | pass | `r2-coder/settle_repro.jsonl` |
| V4: repro re-run with pkill pattern fixed; no Chrome left on the scratch profiles | pass | `r2-coder/leftover-chrome.txt` |
| integration: 42 PASS incl. carousel open 2.3 s / click 2.7 s, slow.html progressive, delayed render | pass | `r2-coder/integration.txt` |
| no test file changed after the tests commit c354f6a | pass | `r2-coder/tests-diff.txt` |
| integration focus checks (3) | not-exercised | integration.txt: screen locked (frontmost=com.apple.loginwindow); unrelated to settle |
| real site carousel settles fast | not-exercised | no real sites in this loop; needs an acceptance run |

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "issue-1-verify", "round": 2, "role": "verifier", "failed_checks": ["carousel + answer streamed into one element (stream-carousel.html) waits for the answer \u2014 branch 2.94 s, marker absent; base 20.21 s timeout, marker present; settle_trace.txt (branch settles at 1.54 s with 'Answer: w1 .. w7')", "same-href SPA re-render with rows rendered one by one (refilter.html, click) waits for the rows \u2014 branch click 2.2 s, NEWDONE absent; base 5.46 s, present; settle_trace.txt (3 of 12 new rows)", "static text + invisible elements appended forever (hidden-nodes.html) settles fast as on base \u2014 branch 20.21 s settle: timeout; base 1.13 s; settle_trace.txt", "static text + invisible elements appended for 6 s (hidden-burst.html) settles as fast as base \u2014 branch 6.86 s; base 1.13 s", "fake-clock replay of the three regressions on branch vs base Tab.settle \u2014 branch: hidden-nodes timeout 20.1 s, stream-carousel settles 3.9 s mid-stream, refilter settles 1.5 s mid-render; base: 0.9 s, 5.7 s, 4.5 s"], "not_exercised": ["integration focus checks (3)", "real site carousel (baylandsgolflinks.com)"], "blocking": 2, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run by verifier: 122 passed (incl. test_allowlist, test_settle) | pass | `r2-verifier/pytest.txt` |
| no test changed since round-2 tests commit c354f6a; c354f6a only adds 17 lines to test_settle.py; test_allowlist.py unchanged vs main | pass | `r2-verifier/tests-diff.txt` |
| no new CDP method: page.py change is only the isolated-world poll expression (+getElementsByTagName('*').length); allowlist test green | pass | `r2-verifier/pytest.txt` |
| integration re-run: 42 PASS incl. carousel open 2.3 s / click 2.7 s, slow.html progressive, delayed render, all stealth probe checks (webdriver, cdp, untrusted input, B5, C7/C10/C11) | pass | `r2-verifier/integration.txt` |
| integration focus checks (3) | not-exercised | integration.txt + leftover-chrome.txt: screen locked (frontmost=com.apple.loginwindow); unrelated to settle |
| proof, issue page carousel.html: branch open 1.73 s / click 3.01 s, no settle: timeout; base open 20.25 s / click 10.8 s, both settle: timeout | pass | `r2-verifier/settle_repro.jsonl` |
| r1 V2 markup carousel: branch 2.03 s no timeout (base 20.49 s timeout); node-moving carousel 1.11 s | pass | `r2-verifier/settle_repro.jsonl` |
| r1 V1 stream.html: branch waits and returns STREAM-COMPLETE (both runs) | pass | `r2-verifier/settle_repro.jsonl` |
| stream.html branch 8.1/9.6 s vs base 5.98 s is Chrome timer throttling, not settle: per-poll trace shows the stream itself ends at ~8.8 s in both impls and both settle 2 polls later | pass | `r2-verifier/settle_trace.txt` |
| slow.html progressive page still waits (branch 3.55 s, Slow ready present) | pass | `r2-verifier/settle_repro.jsonl` |
| carousel + answer streamed into one element (stream-carousel.html) waits for the answer — branch 2.94 s, marker absent; base 20.21 s timeout, marker present; settle_trace.txt (branch settles at 1.54 s with 'Answer: w1 .. w7') | fail | `r2-verifier/settle_repro.jsonl` |
| same-href SPA re-render with rows rendered one by one (refilter.html, click) waits for the rows — branch click 2.2 s, NEWDONE absent; base 5.46 s, present; settle_trace.txt (3 of 12 new rows) | fail | `r2-verifier/settle_repro.jsonl` |
| static text + invisible elements appended forever (hidden-nodes.html) settles fast as on base — branch 20.21 s settle: timeout; base 1.13 s; settle_trace.txt | fail | `r2-verifier/settle_repro.jsonl` |
| static text + invisible elements appended for 6 s (hidden-burst.html) settles as fast as base — branch 6.86 s; base 1.13 s | fail | `r2-verifier/settle_repro.jsonl` |
| fake-clock replay of the three regressions on branch vs base Tab.settle — branch: hidden-nodes timeout 20.1 s, stream-carousel settles 3.9 s mid-stream, refilter settles 1.5 s mid-render; base: 0.9 s, 5.7 s, 4.5 s | fail | `r2-verifier/fakeclock_repro.txt` |
| carousel + results 2.5 s after click (carousel-spa.html, info) — branch 2.98 s with TEE-READY; base 10.89 s timeout | pass | `r2-verifier/settle_repro.jsonl` |
| no throwaway Chrome left after verifier runs; 9222 never used (ports 9335/9336/9337) | pass | `r2-verifier/leftover-chrome.txt` |
| real site carousel (baylandsgolflinks.com) | not-exercised | no real sites in this loop; needs an acceptance run |

Findings:
- **R2-1** (blocking) On a page with a carousel, content that is still streaming/loading settles early with partial content and no 'settle: timeout' hint, because the carousel's text-length swing is larger than the per-poll growth, so the total stays under the high for 4 polls. stream-carousel.html: branch open settled at 1.54 s (trace) / 2.94 s (repro) with 'Answer: w1 .. w7'; base waited (timeout) and had STREAM-COMPLETE. This is exactly the page type the issue targets (carousel pages that also load results), and the DECISIONS/DESIGN claim the rule rests on is refuted. Silent partial content is worse than the old slow-but-flagged timeout. — settle_trace.txt (branch stream-carousel polls: 58, 41, 41, 36, 53 -> settled), settle_repro.jsonl (url=stream-carousel.html), fakeclock_repro.txt (3 s carousel: settles 3.9 s, stream ends 4.8 s), pages/stream-carousel.html
- **R2-2** (blocking) Regression on plain pages without any carousel: an in-place SPA re-render on the same href (old results kept while fetching, then new rows rendered one by one) settles mid-render, because the high comes from the old, larger result list and the new rows never exceed it. refilter.html click: branch returned at 2.2 s with 3 of 12 new rows; base waited (5.46 s) and had all rows. Breaks the issue's own constraint 'keep the SPA case (results rendered after load) working'. — settle_trace.txt (refilter click polls 178 -> 20 -> 33 -> 33 -> 46 -> settled; text = NEW result 0..2), settle_repro.jsonl (url=refilter.html), fakeclock_repro.txt (branch 1.5 s vs base 4.5 s), pages/refilter.html
- **R2-3** (should-fix) The old fast path got stricter: `cur == prev` now includes element count, so a page whose visible text is stable but which keeps adding invisible nodes (ad/analytics tags, pixels) no longer settles via text length, and the calm path also resets on every new count high. hidden-nodes.html: branch open 20.21 s settle: timeout (base 1.13 s); hidden-burst.html (nodes for 6 s): branch 6.86 s (base 1.13 s). The issue's symptom moves to a different class of pages. — settle_repro.jsonl (url=hidden-nodes.html, hidden-burst.html), settle_trace.txt (hidden-nodes: text 45 constant, count 10 -> 92, timeout), fakeclock_repro.txt

### r3-coder — coder round 3

gate: `{"gate": "pass", "stage": "issue-1-coder", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (3)", "real site carousel (baylandsgolflinks.com) settles fast"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R2-1/R2-2/R2-3 reproduced on r2 code, fake clock (hidden-nodes timeout 20.1 s; stream-carousel settles 3.9 s; refilter 1.5 s) | pass | `r3-coder/fakeclock_before.txt` |
| R2-1..R2-4 reproduced on r2 code, real Chrome (stream-carousel marker false; refilter marker false 2.15 s; hidden-nodes 20.47 s timeout; hidden-burst 6.83 s; dots marker false) | pass | `r3-coder/settle_repro_before.txt` |
| red: 3 new unit tests fail on r2 code (committed first as 3b115ad) | pass | `r3-coder/red.txt` |
| unit suite green after fix (125 passed, incl. test_allowlist) | pass | `r3-coder/pytest.txt` |
| fake clock after fix: hidden-nodes 0.9 s, stream-carousel 5.7 s, refilter 4.5 s (all as wanted) | pass | `r3-coder/fakeclock_after.txt` |
| R2-1 real Chrome: stream-carousel.html waits for STREAM-COMPLETE (9.92 s, marker present, no timeout; base 20.46 s timeout) | pass | `r3-coder/settle_repro_after.jsonl` |
| R2-2 real Chrome: refilter.html click waits for NEWDONE (5.61 s, marker present; base 5.49 s) | pass | `r3-coder/settle_repro_after.jsonl` |
| R2-3 real Chrome: hidden-nodes 1.11 s, hidden-burst 1.12 s (base 1.12/1.13 s) | pass | `r3-coder/settle_repro_after.jsonl` |
| issue fix kept: carousel.html open 2.64 s / click 2.98 s, carousel-markup 1.68 s, carousel-clone 1.72 s, no timeouts; slow.html 3.57 s with Slow ready; stream.html marker present | pass | `r3-coder/settle_repro_after.jsonl` |
| poll trace: stream.html settles only after STREAM-COMPLETE text holds 2 polls; refilter click trace | pass | `r3-coder/settle_trace.txt` |
| integration: 42 PASS incl. carousel open 2.0 s / click 2.2 s, settle progressive page, delayed render | pass | `r3-coder/integration.txt` |
| no test file changed after the tests commit 3b115ad | pass | `r3-coder/tests-diff.txt` |
| integration focus checks (3) | not-exercised | integration.txt: screen locked (frontmost=com.apple.loginwindow); unrelated to settle |
| real site carousel (baylandsgolflinks.com) settles fast | not-exercised | no real sites in this loop; needs an acceptance run |

### r3-verifier — verifier round 3

gate: `{"gate": "fail", "stage": "issue-1-verify", "round": 3, "role": "verifier", "failed_checks": ["same-length text that changes faster than every ~0.6 s settles as fast as on main: clock-tenths.html branch 20.21 s settle: timeout (main 1.12 s); viewers.html (random 3-digit counter / 500 ms) branch 20.43 s and 9.83 s (main 1.12 s)", "poll trace of the regression: every poll on clock-tenths shows a new length:hash -> timeout; viewers settles only when 3 polls by chance fall in one 500 ms value", "fake-clock replay (same text sequence to both impls): tenths countdown branch no settle in 20 s vs main 0.93 s; random counter branch 14.88 s vs main 0.93 s; 1 s countdown and static both 0.93 s"], "not_exercised": ["integration focus checks (3)", "real site carousel (baylandsgolflinks.com)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run by verifier: 125 passed (incl. test_allowlist, test_settle) | pass | `r3-verifier/pytest.txt` |
| tests untouched: no test file changed since r3 tests commit 3b115ad; every tests commit since main only adds lines (0 deletions); test_allowlist.py unchanged vs main | pass | `r3-verifier/tests-diff.txt` |
| no new CDP method: production diff only changes the isolated-world poll expression (TEXT_SIG_JS); no Domain.method string added | pass | `r3-verifier/code-diff.txt` |
| integration re-run: 42 PASS incl. carousel open 2.0 s / click 2.1 s, settle progressive page (slow.html), delayed render, all stealth probe checks | pass | `r3-verifier/integration.txt` |
| integration focus checks (3) | not-exercised | integration.txt: screen locked (frontmost=com.apple.loginwindow); unrelated to settle |
| PROOF issue fixed, throwaway Chrome: carousel.html open 2.02 s / click 2.93 s, no settle: timeout (main: 20.26 s / 10.84 s, both settle: timeout) | pass | `r3-verifier/settle_repro.jsonl` |
| two fast carousels (12 combined states): open 2.95 s / click 2.46 s (main 20.51 s / 10.69 s timeout) | pass | `r3-verifier/settle_repro.jsonl` |
| R2-1 re-check: stream-carousel.html waits for STREAM-COMPLETE (8.37 s, marker present) | pass | `r3-verifier/settle_repro.jsonl` |
| R2-2 re-check: refilter.html click waits for NEWDONE (5.49 s; main 5.51 s) | pass | `r3-verifier/settle_repro.jsonl` |
| R2-3 re-check: hidden-nodes.html 1.13 s (main 1.12 s) | pass | `r3-verifier/settle_repro.jsonl` |
| slow.html progressive page waits (3.54 s, Slow ready present) | pass | `r3-verifier/settle_repro.jsonl` |
| hash cost: ~3 MB static text page settles 1.16 s (main 1.16 s); 6000-row page + 1 s countdown 1.14 s (main 1.11 s); 1 s HH:MM:SS countdown 1.08 s | pass | `r3-verifier/settle_repro.jsonl` |
| same-length text that changes faster than every ~0.6 s settles as fast as on main: clock-tenths.html branch 20.21 s settle: timeout (main 1.12 s); viewers.html (random 3-digit counter / 500 ms) branch 20.43 s and 9.83 s (main 1.12 s) | fail | `r3-verifier/settle_repro.jsonl` |
| poll trace of the regression: every poll on clock-tenths shows a new length:hash -> timeout; viewers settles only when 3 polls by chance fall in one 500 ms value | fail | `r3-verifier/settle_trace.txt` |
| fake-clock replay (same text sequence to both impls): tenths countdown branch no settle in 20 s vs main 0.93 s; random counter branch 14.88 s vs main 0.93 s; 1 s countdown and static both 0.93 s | fail | `r3-verifier/fakeclock_repro.txt` |
| no throwaway Chrome left; port 9222 (user agent Chrome) never used | pass | `r3-verifier/leftover-chrome.txt` |
| real site carousel (baylandsgolflinks.com) | not-exercised | no real sites in this loop; needs an acceptance run |

Findings:
- **V3-1** (should-fix) Regression on a page class main handled: visible text that keeps its length but changes faster than every ~0.6 s and does not repeat (a countdown with tenths/centiseconds, a 'N people viewing' random counter, a price ticker with a fixed format) used to settle in ~1.1 s because main compared only innerText length; the branch compares length:hash, sees a new key on almost every poll and waits out the timeout (20 s on open, 10 s on every act) - the issue's own symptom moved to another class of pages. Not covered by DECISIONS #1 trade-offs (which mention only text that never repeats 'still reports settle: timeout', not that main settled these). — settle_repro.jsonl (clock-tenths.html branch 20.21 s settle_timeout=true vs base 1.12 s; viewers.html branch 20.43 s vs base 1.12 s), settle_trace.txt (clock-tenths: every poll new -> settle: timeout; viewers: 9.83 s), fakeclock_repro.txt, pages/clock-tenths.html, pages/viewers.html

### r4-designer — designer round 4

gate: `{"gate": "pass-with-fixes", "stage": "issue-1-design", "round": 4, "role": "designer", "failed_checks": [], "not_exercised": ["real throwaway Chrome run of the prototype (integration / settle_repro)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| fake-clock matrix replay of every negative-case page on origin/main (baseline for the matrix's main column; differential self-check later=0 earlier=0) | pass | `r4-designer/matrix_main.txt` |
| same replay on the r3 branch reproduces the known failures (V3-1: clock-tenths timeout, viewers 13.33 s; differential later=798) | pass | `r4-designer/matrix_r3_branch.txt` |
| design prototype: every row at or under main's time; rows 3-7, slow, static identical to main with no hint; rows 1,2,4 better; row 9 equal (timeout); differential later=0 over 5000 sequences; 'cycling' exactly when earlier than main (mismatches=0) | pass | `r4-designer/matrix_proto.txt` |
| branch unit suite (125, incl. all r1-r3 test_settle.py tests) passes against the prototype settle (scratch copy, not committed code) | pass | `r4-designer/proto_pytest.txt` |
| real throwaway Chrome run of the prototype (integration / settle_repro) | not-exercised | designer writes no code; the prototype lives in a scratch copy. Real-Chrome rows are the r4 verifier's job (design.md, Verification plan) |

Findings:
- **D4-1** (should-fix) The brief requires 'never worse than main on any row'. On row 8 (dots, blink-loading, carousel-spa) the design settles before the results arrive, where main waited for them (by accident). This is unavoidable for any rule that fixes the issue's carousel: before the results arrive the polled text is indistinguishable from row 1. The design makes it visible instead (returns 'cycling', CLI prints a settle: cycling line). The reviewer must accept this as the recorded trade-off or reject the design. — r4-designer/matrix_proto.txt vs r4-designer/matrix_main.txt (row 8 lines)

### r4-design-review — design-reviewer round 4

gate: `{"gate": "pass-with-fixes", "stage": "issue-1-design-review", "round": 4, "role": "design-reviewer", "failed_checks": [], "not_exercised": ["real throwaway Chrome run of the design"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| independent re-run of the designer's fake-clock matrix on origin/main c7fe6a6: matches r4-designer/matrix_main.txt | pass | `r4-design-review/replay_main.txt` |
| independent re-run on HEAD + prototype.diff: every row at or under main except row 8 (flagged 'cycling'); differential later=0, mismatches=0 | pass | `r4-design-review/replay_proto.txt` |
| branch unit suite (125, incl. r1-r3 settle tests) passes against the prototype | pass | `r4-design-review/proto_pytest.txt` |
| real throwaway Chrome run of the design | not-exercised | design stage, no code; the r4 verifier's job per design.md Verification plan |

Findings:
- **DR4-1** (should-fix) Holds only while the stream grows on every poll. A stall of about one carousel cycle makes combined states repeat; the design then settles mid-stream with partial content (flagged cycling), where main timed out with the answer complete. R2-1's symptom, now flagged: belongs to the row-8 trade-off class, but the matrix does not say so. — stall_replay.txt (main False 20.15 s STREAM-COMPLETE present; proto cycling 3.1 s, 'Answer: w1 .. w10')

### rH-coder — coder (fresh, loop 3, implementing the approved design) round 4

gate: `{"gate": "pass", "stage": "issue-1-coder", "round": 4, "role": "coder (fresh, loop 3, implementing the approved design)", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)", "real-Chrome per-row run of the matrix pages (main vs branch, settle_repro.py)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: tests commit 735c901 (matrix rows 1-9 + 4b, differential property, cli line) - 7 fail on the r3 settle code, 271 pass | pass | `rH-coder/red.txt` |
| unit suite green on the rebased branch + implementation (278 passed, incl. test_allowlist and the 2000-sequence differential) | pass | `rH-coder/pytest.txt` |
| tests untouched since the tests commit; no removed/changed test line vs origin/main | pass | `rH-coder/tests-diff.txt` |
| integration: 67 PASS; carousel open 2.1 s / click 2.3 s no timeout; carousel open prints the settle: cycling line; ticker.html 1.5 s with no settle: line; slow.html complete | pass | `rH-coder/integration.txt` |
| designer's fake-clock matrix replayed on the branch: identical to matrix_proto.txt; differential later=0, mismatches=0 | pass | `rH-coder/matrix_branch.txt` |
| A2: SETTLE_JS gives length -1 without a body (as main), 3 for 'abc' | pass | `rH-coder/settle-js-nobody.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); the 3 FAIL lines in integration.txt are the lock-forced NOT EXERCISED ones; diff touches no launch/focus code |
| real-Chrome per-row run of the matrix pages (main vs branch, settle_repro.py) | not-exercised | the r4 verifier's job per design.md Verification plan; not run by the coder |

### rH-verifier — verifier (fresh, burn-down loop 3 round 1, tier high; folder rH-verifier pairs with rH-coder so loop 1's r1-verifier evidence is not overwritten) round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-1-verifier", "round": 1, "role": "verifier (fresh, burn-down loop 3 round 1, tier high; folder rH-verifier pairs with rH-coder so loop 1's r1-verifier evidence is not overwritten)", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, new-tab restore)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on HEAD f6ccf4b (rebased on origin/main c7fe6a6): 278 passed | pass | `rH-verifier/pytest.txt` |
| tests untouched since the loop-3 tests commit 735c901; 0 removed/changed test lines vs origin/main; every old-branch test_settle.py line kept; the 2 rebase-changed t_abx.py lines (ALL_CHECKS[43]->[66], section comment) ruled accepted in DECISIONS.md | pass | `rH-verifier/tests-diff.txt` |
| integration t_abx.py on HEAD: 67 PASS incl. carousel open 2.1 s / click 2.3 s no timeout, `settle: cycling` line on open, ticker.html 1.5 s with no settle line, slow.html and delayed-render still pass, all probe checks pass; the only 3 FAILs are lock-forced NOT EXERCISED focus lines | pass | `rH-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, new-tab restore) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) at 20:27 and 20:31; the diff touches no launch/focus code |
| issue proof (Done-when): local carousel page settles fast in real Chrome on open and click (branch 2.39 s / 2.44 s vs main 20.55 s / 11.06 s timeouts); slow.html (progressive) still complete 3.58 s vs main 3.63 s | pass | `rH-verifier/matrix_real_chrome.txt` |
| main-vs-branch regression run, real Chrome, 30 cases (design matrix rows 1-9 + 4b + 7 hunt pages): no row slower than main (stream.html 9.02 s one-off re-run 4x: branch 6.02-6.04 s, main 6.02-6.06 s); rows 3, 4, 5 keep their markers; content is lost only on the recorded row-8/4b trade-off pages and on carousel-nav (2.5 s), each flagged with `settle: cycling` (see V-1) | pass | `rH-verifier/matrix_real_chrome.txt` |
| design verification plan step 3: designer's fake-clock matrix replayed on HEAD is identical to matrix_proto.txt; differential 5000 sequences later=0, mismatches=0 | pass | `rH-verifier/matrix_branch.txt` |
| tests catch the change: 8 mutants of settle/cli (drop rule 1, drop rule 2, always True, always cycling, no seen reset, seen keyed without hash, no cli line, no-body 0) each fail 1-11 tests | pass | `rH-verifier/mutation.txt` |
| no new CDP method: no CDP-method token in the code diff, TELLS.md and test_allowlist.py unchanged, allowlist tests pass | pass | `rH-verifier/cdp-methods.txt` |

Findings:
- **V-1** (should-fix) On a carousel page, a click whose JS navigation fires after nav_s (2.5 s) now returns on the OLD page: branch 2.60 s, `settle: cycling`, url=carousel-nav.html, LANDED-PAGE absent; main waited (only because the carousel kept it unsettled) and returned 4.31 s on landed.html. Same class as the accepted row 8c (a change arriving after a quiet carousel cycle; main catches it by accident: the no-carousel control plain-nav.html misses it on both main and branch, and a 1.0 s navigation lands on both), and it is flagged, so not blocking; but the recorded trade-off text and the SKILL.md line only speak of missing content, not of the url line showing the page before a delayed navigation. — matrix_real_chrome.txt rows 'carousel-nav.html (2.5 s)' and 'plain-nav.html (2.5 s)'; settle_repro.jsonl; pages/carousel-nav.html, pages/plain-nav.html

### rf1-coder — coder (fresh, burn-down loop 3 fix wave after rH-verifier; folder rf1-coder) round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-1-fix-wave", "round": 1, "role": "coder (fresh, burn-down loop 3 fix wave after rH-verifier; folder rf1-coder)", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the fix wave: 278 passed | pass | `rf1-coder/pytest.txt` |
| tests untouched since the loop-3 tests commit 735c901 (abx/tests, t_abx.py, stealth-check/www): empty diff; the fix wave changes only DECISIONS.md and skills/browser/SKILL.md | pass | `rf1-coder/tests-diff.txt` |
| integration t_abx.py on the fix wave: 70 PASS, 0 FAIL, exit 0, incl. carousel open 2.1 s / click 3.0 s with the cycling line, ticker 1.5 s with no settle line, and the focus checks (screen unlocked this run, frontmost com.google.Chrome) | pass | `rf1-coder/integration.txt` |
| issue proof re-seen in integration: carousel page settles fast on open and click, no settle: timeout | pass | `rf1-coder/integration.txt` |

Findings:
- **V-1** (should-fix) Reproduced in real throwaway Chrome (9338), branch vs main c7fe6a6: carousel-nav.html 'Go late' (JS navigation 2.5 s after click): branch 2.38 s, settle: cycling, url= still carousel-nav.html, LANDED-PAGE absent; main 4.34 s on landed.html?from=late. Control plain-nav.html misses it on both (2.10 / 2.26 s); 'Go soon' (1.0 s) lands on both (3.18 / 3.07 s). Fixed docs-only as the finding proposed: DECISIONS #1 trade-off bullet now lists the late-navigation member with evidence, and the SKILL.md cycling line says the url= line can still show the page clicked from and to wait --text or snapshot again. No code change (the class is the accepted row-8 trade-off, already flagged by the cycling line). — v1_repro.txt, v1_repro.jsonl (first attempt passed the wrong base project path so 'base' ran branch code; discarded, not committed)

### rH2-verifier — verifier (fresh, burn-down loop 3 round 2, narrowed re-verify after fix wave rf1-coder; folder rH2-verifier, not r2-verifier, so loop 1's committed r2-verifier evidence is not overwritten - same convention as rH-verifier) round 2

gate: `{"gate": "pass", "stage": "issue-1-verifier", "round": 2, "role": "verifier (fresh, burn-down loop 3 round 2, narrowed re-verify after fix wave rf1-coder; folder rH2-verifier, not r2-verifier, so loop 1's committed r2-verifier evidence is not overwritten - same convention as rH-verifier)", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on HEAD 22f2944 (merge-base = origin/main c7fe6a6): 278 passed | pass | `rH2-verifier/pytest.txt` |
| tests untouched: git diff 735c901..HEAD over abx/tests, stealth-check/t_abx.py, stealth-check/www is empty; fix wave 253bcf8..22f2944 changes no code (abx/abx diff empty) and no test line, so no new DECISIONS ruling is needed | pass | `rH2-verifier/tests-diff.txt` |
| integration t_abx.py on HEAD 22f2944: 70 PASS, 0 FAIL, exit 0, incl. 'settle: carousel page settles fast on open and click' (open 2.1 s, click 2.3 s, no timeouts), slow.html 3.6 s complete, and the focus checks (screen unlocked, frontmost com.google.Chrome) | pass | `rH2-verifier/integration.txt` |
| issue proof (Done-when): local carousel.html in throwaway real Chrome settles fast on branch (open 2.11 s / click 2.62 s, settle: cycling) vs main timeout (20.33 s / 10.85 s) | pass | `rH2-verifier/regression_table.txt` |
| main-vs-branch regression run, same 30 cases same order (rH-verifier/settle_repro.py), branch 22f2944 vs main c7fe6a6: no case where main does better except the recorded, flagged trade-off rows (8a dots, 8b blink, 8c carousel-spa, carousel-nav 'Go late' = V-1), all of which print `settle: cycling`. The only 'branch slower' row, stream-carousel.html (6.66 s vs 4.53 s), is main returning mid-stream without STREAM-COMPLETE (w21 of w33) while the branch has it, i.e. the branch is better. Stream, refilter, hidden nodes, tickers/clocks, slow, static rows equal within 0.13 s (raw: regression.jsonl, regression.txt) | pass | `rH2-verifier/regression_table.txt` |
| V-1 fix (docs) matches behaviour: after click 'Go late' on carousel-nav.html the branch prints `settle: cycling` and url= still carousel-nav.html (as DECISIONS #1 and SKILL.md now say); main lands on landed.html at 4.46 s; 'Go soon' (1.0 s) lands on both | pass | `rH2-verifier/v1_nav_stdout.txt` |
| V-1 documented backstop works: after the early return, `abx wait --text LANDED-PAGE` exits 0 in 1.99 s on url=landed.html?from=late and the text contains LANDED-PAGE | pass | `rH2-verifier/v1_backstop.txt` |

### r1-review — code reviewer (fresh, burn-down loop 3; reads the whole PR #35 diff at HEAD aa4653a vs origin/main c7fe6a6) round 1

gate: `{"gate": "pass", "stage": "issue-1-review", "round": 1, "role": "code reviewer (fresh, burn-down loop 3; reads the whole PR #35 diff at HEAD aa4653a vs origin/main c7fe6a6)", "failed_checks": [], "not_exercised": ["integration run by the reviewer itself"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on HEAD aa4653a (merge-base origin/main c7fe6a6): 278 passed | pass | `r1-review/pytest.txt` |
| tests untouched since loop-3 tests commit 735c901 (empty diff over abx/tests, t_abx.py, stealth-check/www); no test line removed vs origin/main; test_allowlist.py and TELLS.md unchanged | pass | `r1-review/tests-diff.txt` |
| no CDP-method token added in the abx/abx diff (settle still uses the existing isolated-world Runtime.evaluate via Tab.read) | pass | `r1-review/review-greps.txt` |
| issue proof (Done-when), verifier rH2 real-Chrome run, raw opened by reviewer: carousel.html open 2.11 s / click 2.62 s (main 20.33 s / 10.85 s timeouts); slow.html 3.62 s vs main 3.63 s with marker | pass | `r1-review/../rH2-verifier/regression_table.txt` |
| integration t_abx.py, verifier rH2 run on HEAD^ 22f2944 (aa4653a adds evidence only), raw opened by reviewer: 70 PASS incl. slow.html progressive and delayed-render (SPA) checks, focus checks exercised (frontmost Chrome) | pass | `r1-review/../rH2-verifier/integration.txt` |
| integration run by the reviewer itself | not-exercised | reviewer role is read-only; t_abx.py is lane-A-only with fixed ports; the verifier's run on the same code is cited above |

Closes #1

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU
