# #167 `text` and `wait --text` see iframe and open shadow-root content

**What changed.** `abx text` and `abx wait --text` read `document.body.innerText` of the top document only, so text
in an iframe (a booking widget) or in an open shadow root (a web component) was invisible to them while `snapshot`
listed it: `wait --text` timed out and `text` printed the page shell. Now:

- One reader, `page.TEXT_JS`, in the abx isolated world: `body.innerText`, then the rendered text of each open shadow
  root, nested ones too. `<style>`, a hidden host's content and `visibility:hidden` text stay out; `display:contents`
  wrappers are unwrapped; an `<svg>` adds nothing (real Chrome 158: `r1-coder/spike/spike-shadow.txt`,
  `r1-coder/spike/spike-shipped-reader.txt`).
- `abx text` prints the page's text, then each frame `snapshot` lists under its `- iframe "<name>" -> <url>` line
  (the same helper builds both). Captcha/vendor frames are still never attached or read.
- `abx wait --text` matches the page every 0.3 s. Once the page's own text misses, it also matches each listed frame.
  When the page itself has the text, nothing more is sent than on main (unit test
  `test_wait_lists_no_frames_when_the_page_has_the_text`).
- Fix wave rf1 (r1-verifier V1 blocking, V2 should-fix): `page.FRAMES_SEEN_JS` checks the page and its open shadow
  roots for a rendered iframe first; with none, `text` and `wait` make no AX read at all. `wait` lists frames again as
  soon as that check changes (a late widget, or a frame whose cross-site page commits) and otherwise after max(1 s,
  9 x the last listing's time). Each frame keeps its session and isolated world across listings.

No new CDP method (TELLS B13's mitigation now names `text` and `wait`; B14, new, records the AX-read stall). Settle is
unchanged (#136).

**Proof.** `r1-coder/proof.txt` has the commands verbatim from the same `t_abx.py` run on main's code and on the
branch. On main every wait times out (5-10 s, exit 1) and `text` prints `Frames / Top button` or `Tee times`. On the
branch: `wait --text` on each frame's click result exits 0 in 0.14 s; on an iframe the page adds 1.5 s after loading,
exit 0 in 1.39 s; on text a component renders into its shadow root 1.5 s after loading, exit 0 in 0.77 s (nested
component too). `text` prints the same-origin, cross-site and late frames each under its `- iframe` line, and the
shadow text without its CSS. Main vs branch on the same `t_abx.py`: no check passes on main and not on the branch
(`r1-coder/main-vs-branch.txt`). The 8 new unit tests fail on main's code and pass at the fix (`r1-coder/red.txt`,
`r1-coder/unit.txt`). rf1: 5 more tests fail at r1 and pass at the fix (`rf1-coder/red.txt`, `rf1-coder/unit.txt`, 541
passed); `t_abx.py` at the fix: 121 PASS, 0 FAIL, the 5 #167 checks included (`rf1-coder/integration.txt`).

**Proof at the final code (r2 verifier, 9ed4cf1; code unchanged since 7e9bc3c).** `wait --text` exits 0 on text
only in a same-origin frame, a cross-site frame, a frame added 1.5 s late, an iframe inside an open shadow root, open
and nested shadow roots, and frames that navigate after being listed; main's code times out on every one
(`r2-verifier/proof.txt`). `t_abx.py` run 2: 121 PASS, 0 FAIL, all 5 #167 checks PASS (`r2-verifier/integration-2.txt`
lines 109-114); run 1's two FAILs are the known flakes #209 and #149 (`r2-verifier/flakes.txt`). Main is not better on
any row where both trees do the same work (`r2-verifier/main-vs-branch.txt`). The reviewer read the whole diff at
f3e3cfa: no blocking or should-fix finding (`r1-review/verdict.json`).

**Cost (rf1, `rf1-coder/bench/summary.txt`, 5 alternating trials, main / r1 / rf1).** On a 16 000-element page with
no iframe, a 6 s `wait` made 0 / 5 / 0 AX reads and stalled the page (gaps > 250 ms) median 0 / 4.66 s / 0; `text`
took 0.15-0.17 / 1.20-1.34 / 0.15-0.19 s. With 12 cross-site iframes a 5 s `wait` attached 1 / 61 / 13 times. A page
with a rendered iframe still pays one AX read per `text` and per `wait` listing, as `snapshot` does (0.79-0.94 s once
in a 6 s wait on the big page; TELLS B14). A late widget iframe on the big page is found 1.03-1.33 s after it is
added (main never).

**Gatekeeper.** Every verdict gated (`gates.txt`): r1-verifier fail (V1 blocking, V2 should-fix, both fixed in rf1 and
re-checked by r2-verifier), all others pass. Last verifier (r2) and last reviewer (r1-review) pass with no failed
check. Test changes: none to rule. After the tests commit 694f6d7 the branch only adds lines to `abx/tests` and
`stealth-check/t_abx.py` (test_frames.py +82, 0 removed or changed; `r1-review/tests-diff.txt`), and no merge of main
was needed. `git merge origin/main`: already up to date (main 9a22d50); full unit suite on macOS 541 passed
(`rebased-tests.txt`).

**Unproven / not exercised.** Focus checks: screen locked during every run (`r1-coder/screen-state-*.txt`,
`rf1-coder/screen-state-*.txt`, `r2-verifier/screen-state-integration*.txt`: com.apple.loginwindow); the diff touches no launch or focus code. Closed shadow roots are out of reach by
design; since rf1 that includes an iframe inside one on a page with no other rendered frame (`rf1-coder/spike-frames.txt`).
An iframe added inside another frame is found only at the periodic relist: 9.2-10.2 s on a 16 000-element page
(main never finds it; `r2-verifier/probe/summary.txt` N5).

**Deferred (follow-up issues).**
- #218: a page with a rendered iframe still pays one page AX read per `text` and per `wait` listing (RF1, and the
  reviewer's RV1-4 on the first page-text miss); suggested fix finds frames without the page's AX tree.
- #219: `wait --text` finds a frame added inside another frame only at the periodic relist (r2 verifier, N5).
- #220: nits V3 (blank lines in shadow text), R2-N1, RV1-1, RV1-2, RV1-3 (SKILL.md wording on closed shadow roots).
- The coder's C2 (flaky #164 RV1 key-window check) was added to #209 (same mechanism) rather than filed again.

**Decisions made without you.** All in DECISIONS.md "`text` and `wait --text` read open shadow roots and the frames
`snapshot` lists": frame and shadow text follow the page's text rather than sitting in place; `wait` lists frames
only after the page misses; no guard on the listing's AX read (`r1-coder/spike/spike-nav-ax.txt`: 0 errors in 76
reads across a navigation); r1 accepted an AX read on frameless pages, which rf1 removes. rf1 (same entry, last bullet): no
listing on a page with no rendered frame; relist on change or after 9x the last listing; hidden frames left out of the
check; the AX-read cost on pages with a rendered iframe accepted. Gatekeeper: folded C2 into #209; dropped the proposed
"TELLS.md has no row for the AX-read stall" issue as stale (rf1 added TELLS B14); filed the open nits as #220 although
the loop cap was not reached (no should-fix was left, so no fix wave was due).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-167-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 5, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at fix 1964824: 536 passed (8 new #167 tests in test_frames.py included) | pass | `r1-coder/unit.txt` |
| tests first: full unit suite at the tests commit 694f6d7 (main's code): 8 failed, each on the missing behaviour (no frame lines in `text`, `wait` timing out on frame-only text, no frame listing); 528 passed | pass | `r1-coder/red.txt` |
| integration t_abx.py at fix 1964824 (lane A, local pages, Chrome 158 on 9335): 121 PASS, 0 FAIL, 3 not exercised (screen lock only), probe-wide stealth checks pass with the new shadow.html page | pass | `r1-coder/integration.txt` |
| issue proof (Done-when): on frames.html `wait --text` exits 0 on each frame's click result (0.14 s); on frames.html?late=1500 `wait --text 'late frame button'` exits 0 in 1.39 s on an iframe the page adds 1.5 s after loading, `abx text` prints the same-origin, cross-site and late frames' text each under its `- iframe` line; on shadow.html `wait --text '3 tee times found'` exits 0 in 0.77 s, nested shadow text too, `abx text` prints both without the <style> or the replaced text. Main's code: every one of these waits times out and `text` prints the page shell | pass | `r1-coder/proof.txt` |
| main vs branch, same t_abx.py at 694f6d7: no check passes on main and not on the branch; the 5 #167 checks go FAIL -> PASS (plus #164 RV1, a main flake, see C2) | pass | `r1-coder/main-vs-branch.txt` |
| tests untouched after the tests commit 694f6d7 (empty diff at 1964824); the tests commit only adds lines vs origin/main (101+1+52, 0 removed) | pass | `r1-coder/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state-integration.txt and screen-state-integration-red.txt show com.apple.loginwindow before both runs; integration.txt lists them as NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-167-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run (repro/, lag/, integration-main.txt): main does better on a heavy frameless page: wait returns 0.56-1.38 s after page text appears (main 0.05-0.24 s) and the page's main thread is frozen 4.5-4.8 s of a 6 s wait (main 0 ms), 5 trials each"], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 1, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at d52c862: 536 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on the branch, two runs: all 5 #167 checks PASS in both (120 PASS each); the one FAIL in each run is a known flake that passes in the other run and on main's code: #164 RV1 (#209 key-window mechanism) in run 1, #34 popup-during-wait (#149: the popup page was never requested, headers.jsonl) in run 2; neither touches code this diff changes | pass | `r1-verifier/integration.txt` |
| tests untouched after the tests commit 694f6d7 (empty diff to d52c862); the tests commit only adds lines vs 9a22d50 (101+1+52, 0 removed), so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-diff.txt` |
| issue proof (Done-when): frames.html wait --text on each frame's text exits 0 (0.1 s); a late cross-site iframe and late same-origin frame text exit 0 in 1.4 s / 0.2 s; shadow.html wait --text on shadow and nested shadow text exits 0 within the 1.5 s render delay; text prints frame text under each `- iframe` line and shadow text without CSS; also an iframe inside an open shadow root (v-shadowframe.html). Main's code: every one of these waits times out | pass | `r1-verifier/proof.txt` |
| main-vs-branch regression run (repro/, lag/, integration-main.txt): main does better on a heavy frameless page: wait returns 0.56-1.38 s after page text appears (main 0.05-0.24 s) and the page's main thread is frozen 4.5-4.8 s of a 6 s wait (main 0 ms), 5 trials each | fail | `r1-verifier/main-vs-branch.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state-integration.txt, screen-state-integration-2.txt, screen-state-integration-main.txt show com.apple.loginwindow; t_abx lists them NOT-EXERCISED. The diff touches no launch or focus code. |

Findings:
- **V1** (blocking) Severity (a): main does better on the same reproduction. `wait --text` takes a full Accessibility.getFullAXTree of the page about once a second for as long as the page's own text misses, even on a page with no iframe. On v-heavy2.html (~16 000 elements, no iframe) each read takes 977-1142 ms (n=47, median 1028) on the renderer main thread, so reads run nearly back to back: in a 6 s wait for absent text the page's main thread is frozen 4.5-4.8 s (5-6 gaps of 0.9-1.0 s; 5/5 trials; main: 0 gaps, 5/5), every gap overlapping one abx AX read (26/26), and page polls drop from 23 to 7. When the page itself adds the awaited text, wait returns 0.56-1.38 s after it appears vs 0.05-0.24 s on main (5 trials each, ranges do not overlap). `text` on the same page goes 0.15 s -> 1.22-1.26 s (3 runs each) with one ~1 s freeze per call. The issue's proposed fix required that pages without frames cost nothing more; DECISIONS.md #167 says listing once a second 'bounds the AX reads', which does not hold once a read takes ~1 s. The freezes are page-visible (a page can time its own event loop); TELLS.md has no row for AX-read stalls. — main-vs-branch.txt section B; lag/branch/results.json, lag/main/results.json, lag/branch/alignment.txt; repro/branch/results.json and repro/main/results.json rows 'R8 ...'
- **V2** (should-fix) Each relisting attaches anew to every out-of-process frame and creates a new isolated world in every frame, and none is released until the command ends. In a 5 s wait for absent text on a page with 12 cross-site iframes: 61 Target.attachToTarget, 61 Page.createIsolatedWorld, 65 AX reads, 223 Runtime.evaluate (main: 1, 1, 0, 20). This grows linearly with --timeout (a 60 s wait would make ~720 sessions and worlds). The coder's C3 called it unmeasured; this is the measurement. Not page-visible as far as known. — repro/branch/results.json and repro/main/results.json row 'R7 wait never (5 s)'; repro/branch/cdp.jsonl

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-167-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 7e9bc3c: 541 passed (5 new rf1 tests in test_frames.py included) | pass | `rf1-coder/unit.txt` |
| tests first: the 5 new tests at c025383 (r1 head) plus only the new FRAMES_SEEN_JS constant fail, each on the behaviour: `text` and `wait` read the AX tree on a page with no frame (1 and 3 reads), a 0.3 s listing repeated every second (4 listings in 4 s), a late widget costing a third listing, 3 attaches to the same frame; 32 passed | pass | `rf1-coder/red.txt` |
| tests untouched after the tests commit 694f6d7: test_frames.py +82 lines, 0 removed or changed (no DECISIONS.md ruling needed) | pass | `rf1-coder/tests-diff.txt` |
| integration t_abx.py at 7e9bc3c (lane A, local pages, Chrome 158 on 9335): 121 PASS, 0 FAIL, 3 not exercised (screen lock only), exit 0 | pass | `rf1-coder/integration.txt` |
| issue proof (Done-when): the 5 #167 t_abx checks pass at 7e9bc3c: wait --text on each iframe's click result (0.1 s), on an iframe added 1.5 s late and late text in another (0.8 s, 0.2 s), text under each `- iframe` line, wait --text on open and nested shadow text (0.7 s, 0.1 s), shadow text without <style> | pass | `rf1-coder/integration.txt` |
| main vs branch on r1-verifier V1/V2 reproductions, 5 alternating trials of main / r1 (c025383) / rf1 (7e9bc3c) on one throwaway Chrome: 16 000-element page with no iframe, 6 s wait: AX reads 0 / 5 / 0, page-logged stall median 0 / 4.66 s / 0 (range 0-337 ms / 4.57-5.11 s / 0-284 ms); `text` 0.15-0.17 / 1.20-1.34 / 0.15-0.19 s; page text arriving late: returned at the first page-text poll after it in every main and rf1 trial (0.10-0.35 / 0.13-0.37 s, poll phase: bench/latency-phase.txt); 12 cross-site iframes, 5 s wait: attaches 1 / 61 / 13, isolated worlds 1 / 61 / 13. Main is not better on any V1/V2 row; rows with a rendered iframe are finding RF1 | pass | `rf1-coder/bench/summary.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state-integration.txt (and screen-state-bench.txt, screen-state-repro.txt) show com.apple.loginwindow; integration.txt lists them NOT-EXERCISED. The diff touches no launch or focus code. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-167-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 9ed4cf1: 541 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at 9ed4cf1, two runs: run 2 121 PASS 0 FAIL exit 0; run 1 119 PASS with 2 FAILs that are known flakes (#164 V1 = #209 key-window signature, #34 popup = #149, the popup page never requested; both PASS in run 2); all 5 #167 checks PASS in both | pass | `r2-verifier/integration-2.txt` |
| tests untouched after the tests commit 694f6d7: test_frames.py +82 lines in 0c8a176, 0 removed or changed lines; no merge of main into the branch; no DECISIONS.md ruling needed | pass | `r2-verifier/tests-diff.txt` |
| issue proof (Done-when) at 9ed4cf1: wait --text exits 0 on text only in a same-origin frame, a cross-site frame, a frame added 1.5 s late, an iframe inside an open shadow root, open and nested shadow roots, and frames that navigate after being listed; text prints each frame's text under its `- iframe` line and shadow text without CSS; main's code times out on every one of these waits | pass | `r2-verifier/proof.txt` |
| main-vs-branch regression run (r1-verifier's verify167.py and lag167.py unchanged, plus r2probe.py and r2heavyframe.py): main does not do better on any row where both trees do the same work; V1 rows: heavy frameless page AX reads 0 vs 0, stall in a 6 s wait within main's noise (gaps 0-2 of 259-359 ms vs main 0-1 of 352 ms, 5 trials), text 0.15-0.21 s both; V2 row: 13 attaches and isolated worlds in a 5 s wait on 12 frames (r1 head 61) | pass | `r2-verifier/main-vs-branch.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state-integration.txt and screen-state-integration-2.txt show com.apple.loginwindow; t_abx lists them NOT-EXERCISED. The fix wave touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-167-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at PR head f3e3cfa (code 7e9bc3c): 541 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched diff: no merge of main into the branch; 0 removed or changed lines in abx/tests and stealth-check/t_abx.py after the tests commit 694f6d7 and vs origin/main (236 lines added only); no DECISIONS.md ruling needed | pass | `r1-review/tests-diff.txt` |

### gatekeeper

| check | result | evidence file |
|---|---|---|
| gate.py on every verdict.json (5): r1-verifier fail (fixed in rf1, re-checked in r2), the rest pass | pass | `gates.txt` |
| `git merge origin/main` (already up to date, 9a22d50) and full unit suite on macOS: 541 passed | pass | `rebased-tests.txt` |
