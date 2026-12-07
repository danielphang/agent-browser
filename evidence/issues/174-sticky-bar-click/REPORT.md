# #174 — click wheels a target out from under a fixed or sticky bar

## What changed
`Tab.click_node` (abx/abx/page.py) no longer refuses at once when an in-viewport click point lands under a fixed or
sticky header or footer. It wheels the element toward the middle of its innermost scroller or frame (else the page)
with the existing C7/C11 `_wheel_toward` wheel steps, re-measures and hit-tests again, then clicks. `hover` takes the
same path. It still refuses with no input when the hit node spans the viewport (a backdrop: D9 holds) or when the
same node is hit on the wheel area's middle row (a cover no wheel can clear), and refuses with the cover's own reason
once a wheel leaves the point under the same cover (page end, a cover that moves with the element). A cover in a
frame around the element's (a same-origin iframe under the page's sticky header) is now judged and named by that
frame and wheeled clear. No new CDP method (`r3-verifier/cdp-methods.txt`). Docs: SKILL.md, DESIGN-abx.md, TELLS.md
(C11/D9), DECISIONS.md. New fixture `stealth-check/www/sticky.html`, 3 `sticky:` checks in t_abx.py, 12 unit tests in
`abx/tests/test_sticky_click.py`.

## Proof
- Done-when, integration at the final code (cdd03bf; later commits are evidence only): the row under the 120 px
  sticky header is pressed at clientY 363 after abx's own wheel, the row under the fixed footer at 729 of 1459, and
  the footer link under a full-page backdrop is refused `covered by div` with 0 wheels and 0 mousedowns;
  `probe: no scroll without wheel (C7/C11)` passes; 133 PASS, 0 FAIL (`r3-verifier/integration.txt`).
- Main vs branch, same script: main refuses all nine bar cases (A1, A2 twice, B1-B5, D1), the branch clicks or hovers
  all nine; A3, B6, C1 are refused on both with the same message (`r3-verifier/repro-main.txt`, `repro-branch.txt`).
- Unit suite 623 passed after `git merge origin/main` (a8e123e, already up to date) on macOS (`rebased-tests.txt`).
- Tests diff after the tests commit ad0030e: 366 added lines, 0 removed or changed, no merge commit, so no ruling is
  needed (`r1-review/tests-untouched.txt`, rechecked by the gatekeeper at 65b35fc). Gates: `gates.txt`.
- Gatekeeper spot check: opened `r3-verifier/integration.txt` (lines 100-102, 136, SUMMARY), `r3-verifier/repro-branch.txt`
  A1, `r3-verifier/repro-main.txt` refusals, `r1-review/unit.txt` and `tests-untouched.txt`; each says what its verdict claims.

## Unproven / not-exercised
- The 5 focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) were not
  exercised: the screen was locked (`r3-verifier/screen-state.txt`, `com.apple.loginwindow`). The diff does not
  touch chrome.py launch/focus code or cli.py's command flow around `restore_front`.
- Reviewer nits not acted on: RV1 (reader load of `hit_cover`/`_wheel_toward`; a NamedTuple would help), RV2 (pointer
  parked on an outer-frame header might open a hover menu; assumption, not reproduced). RV3 is answered in the PR
  body's Scope line. Verifier r3 nit F1 is filed as #244.
- Not measured: whether Chrome reports a cross-site iframe's bar as its `<iframe>` element in the parent frame.

## Deferred
Not at the loop cap; no should-fix is open. Filed for a problem main already has: #244 (a wheel over a non-scrolling
iframe chains to the page, which scrolls with no wheel event; also carries r3 nit F1).

## Decisions made without the user
- INTENT kept other-frame covers and the cover wording out of scope; fix wave rf1 (verifier r1 V1) brought covers from
  a frame around the element's in scope: they are wheeled clear and named by that frame (DECISIONS.md, #174 entry).
- rf2's stop rule is "the same cover as at the last wheel", not the verifier's suggested "no nearer the middle",
  which still scrolled the page to its top (`rf2-coder/gap-rule-trace.txt`).
- The gatekeeper merged two proposed issues about scroll chaining over an iframe into #244, and dropped the
  conditional R2-1 follow-up because verifier r3 closed R2-1.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after a new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 6, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: ad0030e adds abx/tests/test_sticky_click.py (6 tests), 3 t_abx.py checks and stealth-check/www/sticky.html; 43b9ef2 adds one test. Red at main's page.py: the header, footer and scroll-container tests fail with `covered by header`, the 4 refusal guards pass | pass | `r1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) at 7b8b2ce: 618 passed | pass | `r1-coder/unit.txt` |
| issue proof, integration (Done-when): t_abx.py `sticky:` checks pass in both runs. Row under the 120 px sticky header after `scroll down 300` clicked after abx's own wheel (press clientY 352 / 363); row under the 90 px fixed footer clicked from a fresh load (clientY 729 of 1459); footer-band link under the full-page backdrop refused `covered by div`, wheels=0, no mousedown | pass | `r1-coder/integration.txt` |
| issue proof, unit (Done-when): fake hit node in the top band and the bottom band wheeled clear and pressed outside the bar; backdrop refused with no pointer input; mid-screen cover refused with no wheel; cover moving with the element refused; end of page keeps `covered by footer`; sticky header in an off-centre scroll container wheeled over that container. Each rule's mutant fails exactly its own test | pass | `r1-coder/mutants.txt` |
| main-vs-branch regression run, same repro.py on sticky.html (throwaway Chrome 9335, 1200x1459): main a8e123e refuses the header row (`covered by pre`) and the footer row twice (`covered by footer`); the branch clicks both on the first try; both refuse the backdrop link with 0 wheel events | pass | `r1-coder/repro-branch.txt` |
| tests-untouched diff: git diff ad0030e -- abx/tests stealth-check/t_abx.py = 31 added lines (43b9ef2), 0 removed or changed | pass | `r1-coder/tests-untouched.txt` |
| integration t_abx.py (lane A, screen locked), two runs on the same code: 132 PASS, 1 FAIL, 5 not exercised each. The FAILs differ (run 1: #34 wait-popup; run 2: #164 RV1 key window), each passes in the other run, and each matches an open flake on main (#149, #209). No check fails in both | pass | `r1-coder/flakes.txt` |
| focus checks (front restored after launch, no focus steal, front restored after a new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before both runs; t_abx.py printed NOT-EXERCISED for these 5 checks. The diff does not touch launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 3, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at aec104d (code commit 7b8b2ce): cd abx && uv run pytest -q -> 618 passed (includes test_allowlist; no CDP method name on any added line, allowlist file unchanged: cdp-methods.txt) | pass | `r1-verifier/unit.txt` |
| integration t_abx.py, run 1 at aec104d (run 2: next check; flake analysis: flakes.txt; tell lines: probe-wide.txt) (screen locked): 132 PASS, 1 FAIL, 5 NOT-EXERCISED each. All 3 `sticky:` checks and every `probe:` tell check (no untrusted input, no scroll without wheel, >=10 moves before each mousedown, webdriver false) pass in both. The single FAIL differs per run (run 1 #164 RV1, run 2 #164 V1 = open #209), each passes in the other run, and main 363e48b fails RV1 with the identical key list: a main flake, not this change | pass | `r1-verifier/integration.txt` |
| integration t_abx.py run 2, same code: 132 PASS, 1 FAIL (#164 V1, open flake #209; RV1 passes here), 5 NOT-EXERCISED; all 3 sticky checks pass | pass | `r1-verifier/integration-run2.txt` |
| integration focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow before both runs; t_abx.py printed NOT-EXERCISED for these 5. The diff does not touch launch or focus code. |
| tests-untouched diff: git diff ad0030e HEAD -- abx/tests stealth-check/t_abx.py = 0 removed or changed lines (43b9ef2 adds 31 lines to test_sticky_click.py); no DECISIONS.md ruling needed | pass | `r1-verifier/tests-untouched.txt` |
| issue proof (Done-when), real abx on sticky.html in throwaway Chrome at the committed code (page.py sha1 780fe41): row under the sticky header after `scroll down 300` clicked after abx's own wheel (press clientY 351, below the 120 px header); row under the fixed footer clicked on the first try from a fresh load (clientY 729 of 1459); footer link under the full-page backdrop refused `covered by div` with 0 wheels and 0 mousedowns; hover takes the same path (wheeled, no mousedown). t_abx.py sticky checks pass in both runs; unit test with a fake hit node in the top band passes | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch regression run, same repro.py, 9 cases (main = git archive of a8e123e, page.py sha1 e248849 printed by the run): main refuses A1, A2 (twice), B1, B3 where the branch clicks/hovers; both refuse A3 with 0 wheels; B2, B4, B5 refused on both with the same message; B6 refused on both with the same message and close ref (the branch also scrolls the page, see V4). No case where main does better (branch side: repro-branch.txt) | pass | `r1-verifier/repro-main.txt` |

Findings:
- **V1** (should-fix) A button in a same-origin iframe that sits under the PARENT page's sticky header is still refused at once with `covered (by something outside its frame)`, no wheel: DOM.getNodeForLocation returns the parent's header with the parent's frameId, and that branch returns stuck=True. A person would scroll it out exactly as on the top-level page. Not a regression (main refuses the same way), but the fix stops short on a frame path the unit tests do not cover. DECISIONS.md justifies it with 'its box cannot be read from this frame', yet the wheel decision needs only SPANS_JS on the hit node, not its box — repro-branch.txt B2 vs repro-main.txt B2 (www/v-iframe.html, v-iframe-inner.html)
- **V2** (should-fix) In the new covered branch the wheel area is the scroll container's on-screen box, which includes the strip under the bar. When the pointer already rests there, over the page-level header, it is not moved, and the wheel goes to the root scroller instead of the pane. The pane does not move, the box is unchanged, and the click is refused `covered by header`. The pointer stays put, so the retry SKILL.md allows fails the same way. When the pointer starts outside the area, the random point lands in the covered strip with probability strip/area (about 11% on this page), so B3's success is probabilistic. — repro-branch.txt B4 (pointer parked by `hover Header link`: refused, 1 wheel event, pane unmoved) vs B3 (pointer beside the pane: clicked at clientY 389); www/v-pane-header.html
- **V3** (should-fix) A header taller than a quarter of the viewport still refuses with no wheel for targets in the band: a 420 px sticky header on the 1459 px test viewport, row at viewport y 380..410 → `covered by header`, 0 extra wheels. On a typical laptop agent viewport (~800 px) the cut-off is a ~200 px header (header + nav + promo strip), so a user on a short window hits the original bug. The coder recorded this limit (C3, DECISIONS.md); main refuses the same way. — repro-branch.txt B5 (wheels 4 before and after the click: only `scroll down 300`) vs repro-main.txt B5; www/v-tall-header.html

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at e830fdf: cd abx && uv run pytest -q -> 622 passed (618 + 4 rf1 tests; test_allowlist included) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at e830fdf (screen locked): 133 PASS, 0 FAIL, 5 not exercised, exit 0; all 3 sticky: checks pass and every probe-wide tell check passes (no scroll without wheel, >=10 moves before each mousedown, no untrusted input, webdriver false) | pass | `rf1-coder/integration.txt` |
| integration focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow before the run; t_abx.py printed NOT-EXERCISED for these 5. The rf1 diff does not touch launch or focus code. |
| tests-untouched: git diff ad0030e HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (151 added, in test_sticky_click.py: r1 43b9ef2 plus rf1 407f7e4 and 878ac28); neither rf1 fix commit touches a test file; no DECISIONS.md ruling needed | pass | `rf1-coder/tests-untouched.txt` |
| issue proof (Done-when) at e830fdf, real abx on sticky.html in a throwaway Chrome: row under the sticky header clicked after abx's own wheel (A1, press clientY 347, below the 120 px header), row under the fixed footer clicked on the first try (A2, clientY 729 of 1459), backdrop link refused `covered by div` with 0 wheels and 0 mousedowns (A3); hover takes the same path (B1); t_abx sticky: checks pass | pass | `rf1-coder/repro-branch.txt` |
| main-vs-branch regression run, verifier r1's repro.py unchanged: branch e830fdf (repro-branch.txt) vs main a8e123e (../r1-verifier/repro-main.txt). Main refuses A1, A2, B1, B2, B3, B4, B5; the branch clicks or hovers all seven. A3 and B6 refused on both with the same message, and on the branch B6 now sends no wheel (scrollY stays 600). scrollNoWheel 0 on every branch page. No case where main does better | pass | `rf1-coder/repro-branch.txt` |

### r2-verifier — verifier round 2

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 1c829c9 (code e830fdf): cd abx && uv run pytest -q -> 622 passed, exit 0 (test_allowlist included) | pass | `r2-verifier/unit.txt` |
| integration t_abx.py run 1 at 1c829c9 (screen locked): 132 PASS, 1 FAIL, 5 not exercised. The one FAIL is `wait: tab the page opened during wait --text is adopted by the next command (#34)`, the open flake #149 (same line in many unrelated branches and in evidence/issues/14-nav-header-parity/r4-verifier/loop3/integration-main.txt); it passes in run 2 and the diff does not touch wait or tab adoption. All 3 `sticky:` checks and `probe: no scroll without wheel (C7/C11)` pass | pass | `r2-verifier/integration.txt` |
| integration t_abx.py run 2, same code: 133 PASS, 0 FAIL, 5 not exercised, exit 0; all 3 sticky checks and every probe-wide tell check pass | pass | `r2-verifier/integration-run2.txt` |
| integration focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow before both runs; t_abx.py printed NOT EXERCISED for these 5. The diff does not touch launch or focus code. |
| tests-untouched: git diff ad0030e HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (151 added in test_sticky_click.py), fix wave d049d8a..HEAD 0 removed; no merge of origin/main on the branch; no DECISIONS.md ruling needed | pass | `r2-verifier/tests-untouched.txt` |
| issue proof (Done-when) at 1c829c9, real abx on sticky.html in a throwaway Chrome: A1 row under the sticky header clicked after abx's own wheel (press clientY 350, below the 120 px header, 7 wheels after `scroll down 300`'s 4); A2 row under the fixed footer clicked on the first try (clientY 729 of 1459); A3 backdrop link refused `covered by div` with 0 wheels and 0 mousedowns; B1 hover takes the same path. t_abx sticky checks pass in both runs; the rf1 tests fail on r1's code (red-on-r1-code.txt: 4 failed, 7 passed) | pass | `r2-verifier/repro-branch.txt` |
| main-vs-branch regression run, same repro.py (r1-verifier's script plus case C1), main = git archive of origin/main a8e123e (page.py sha1 e248849 printed by the run) vs branch 1c829c9 (sha1 a6f05f3): main refuses A1, A2 (twice), B1, B2, B3, B4, B5; the branch clicks or hovers all seven. A3, B6, C1 refused on both with the same message. B6 sends no wheel on the branch (scrollY stays 600). No case where the branch's outcome is worse; C1 has extra input before the same refusal (finding R2-1). Branch side: repro-branch.txt (and repro-branch-run1.txt, a first run without C1, same outcomes) | pass | `r2-verifier/repro-main.txt` |

Findings:
- **R2-1** (should-fix) Coder rf1 C1, now reproduced. A button in a same-origin iframe that cannot scroll, under that frame's own 100 px fixed header (a layout no person can click), after `abx scroll down 500`. Main refuses `covered by header` with no input. The branch puts the pointer on the frame's middle row and wheels 10 times. The frame cannot scroll, so each wheel chains to the page, and the page goes from scrollY 500 to 0 with 7 more scroll events that carry no wheel event of their own in the page document. Then the box stops moving and it refuses with the same message. The frame's box moves with the element and its bar, so the point never nears the area's middle, and the landing hit test never stops it. The agent sees the same result as on main. But a refused click scrolls the whole page and sends 10 wheels, against INTENT's 'at most one trip toward the middle', and it shows the scroll-without-wheel pattern that DECISIONS.md says the frame-around rule avoids. I rate it should-fix, not blocking. The outcome matches main's. The pattern is browser scroll chaining, which main's own `abx scroll` already produces on this page (repro-main.txt C1 before click: scrollNoWheel=2; B2: 1), so it is not a new tell. And r1's V4 (a refused click that scrolls the page) was a nit. — repro-branch.txt C1 (click: inner wheels 3->13, page scrollY 500->0, scrollNoWheel 3->10) vs repro-main.txt C1 (click: no change); timeline.txt (the page's no-wheel scroll times 5253-7678 ms fall during the click, after the scroll command's 2253-2420); www/v-c1.html, www/v-c1-inner.html

### rf2-coder — coder round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at a76572f: cd abx && uv run pytest -q -> 623 passed (622 + the rf2 test; test_allowlist included), exit 0 | pass | `rf2-coder/unit.txt` |
| integration t_abx.py at a76572f, two runs (screen locked): run 2 133 PASS, 0 FAIL, 5 not exercised, exit 0, all 3 `sticky:` checks and every probe-wide tell check (incl. `probe: no scroll without wheel (C7/C11)`) pass. Run 1 (integration.txt) 132 PASS, 1 FAIL: `type: a focusable icon that focuses its field 100 ms after the click ... (#164 V1)`, the open flake #209 (its first key event is the previous command's keyup ('u','e','latefield'), the signature #209 names; the same FAIL line is in 47 earlier evidence files, main's own run included: evidence/issues/166-challenge-once-per-document/r2-verifier/integration-main.txt). It passes in run 2, and the rf2 diff touches no type or key code | pass | `rf2-coder/integration-run2.txt` |
| integration focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow before every run; t_abx.py printed NOT-EXERCISED for these 5 in both runs. The rf2 diff does not touch launch or focus code. |
| tests-untouched: git diff ad0030e HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (180 added, all in test_sticky_click.py; this wave d607f1d..HEAD adds 29, 0 removed); no merge of origin/main on the branch; no DECISIONS.md ruling needed | pass | `rf2-coder/tests-untouched.txt` |
| issue proof (Done-when) at a76572f, real abx on sticky.html in a throwaway Chrome (verifier r2's repro.py, unchanged but its docstring's first line): A1 row under the sticky header clicked after abx's own wheel (press clientY 359, below the 120 px header); A2 row under the fixed footer clicked (clientY 729 of 1459); A3 backdrop link refused `covered by div` with 0 wheels and 0 mousedowns; B1 hover takes the same path. The t_abx `sticky:` checks pass in both runs | pass | `rf2-coder/repro-after.txt` |
| main-vs-branch regression run, same repro.py: branch a76572f (repro-after.txt) vs main a8e123e (../r2-verifier/repro-main.txt; origin/main is still a8e123e). Main refuses A1, A2, B1, B2, B3, B4, B5; the branch clicks or hovers all seven. A3, B6 and C1 are refused on both with the same message. C1 (R2-1), before vs after the fix (repro-before.txt vs repro-after.txt; timeline.txt): before, the click took the page from scrollY 500 to 0 with scrollNoWheel 0 -> 7 and 14 wheels in the frame; after, one trip, 500 -> 326, scrollNoWheel 1 -> 3 (both at 5190/5271 ms, inside the click), no page wheel added. No case where main does better on outcome | pass | `rf2-coder/repro-after.txt` |

### r3-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at cdd03bf (code a76572f): cd abx && uv run pytest -q -> 623 passed, exit 0 (test_allowlist included) | pass | `r3-verifier/unit.txt` |
| integration t_abx.py at cdd03bf (screen locked): 133 PASS, 0 FAIL, 5 not exercised, exit 0. All 3 `sticky:` checks pass (header row pressed at clientY 363 below the 120 px header; footer row at 729 of 1459; backdrop link refused `covered by div` with 0 wheels and 0 mousedowns) and `probe: no scroll without wheel (C7/C11)` passes | pass | `r3-verifier/integration.txt` |
| integration focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow before the integration run and before the repro runs; t_abx.py printed NOT-EXERCISED for these 5. The rf2 diff does not touch launch or focus code. |
| tests-untouched: git diff ad0030e HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (180 added, all in test_sticky_click.py); this fix wave d607f1d..HEAD adds 29, removes 0; no merge of origin/main on the branch (origin/main is still a8e123e, an ancestor). No DECISIONS.md ruling needed | pass | `r3-verifier/tests-untouched.txt` |
| issue proof (Done-when) at cdd03bf, real abx on sticky.html in a throwaway Chrome (port 9335, local pages only): A1 row under the sticky header clicked after abx's own wheel (press clientY 354, below the 120 px header; scrollY 300 -> 0, wheels 3 -> 10, scrollNoWheel 0); A2 row under the fixed footer clicked on the first try (clientY 729 of 1459); A3 backdrop link refused `covered by div` with 0 wheels and 0 mousedowns; B1 hover takes the same path. Plus the t_abx `sticky:` checks above | pass | `r3-verifier/repro-branch.txt` |
| main-vs-branch regression run, same repro.py (rf2's plus case D1), main = git archive of origin/main a8e123e (page.py sha1 e248849 printed by the run) vs branch cdd03bf (page.py sha1 b743229). Main refuses A1, A2 (twice), B1, B2, B3, B4, B5, D1; the branch clicks or hovers all nine. A3, B6, C1 are refused on both with the same message. No case where main does better on outcome. C1 (R2-1) on the branch: one trip, page scrollY 500 -> 340, 2 frame wheels, scrollNoWheel 0 -> 2, then `covered by header` (r2: 500 -> 0, 10 wheels) | pass | `r3-verifier/repro-main.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py (reviewer did not run it: lane-A run owned by the verifier, one at a time)", "issue proof and main-vs-branch regression run (reviewer read, did not rerun)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at c63cf64: cd abx && uv run pytest -q -> 623 passed, exit 0 (test_allowlist included) | pass | `r1-review/unit.txt` |
| tests-untouched: git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (366 added across 5 test commits); no merge of origin/main on the branch; no ruling needed | pass | `r1-review/tests-untouched.txt` |
| integration t_abx.py (reviewer did not run it: lane-A run owned by the verifier, one at a time) | not-exercised | Reviewer role. r3-verifier ran it at cdd03bf (133 PASS, 0 FAIL, 3 sticky checks and probe 'no scroll without wheel' pass; ../r3-verifier/integration.txt); git diff --stat cdd03bf HEAD outside evidence/ is empty, so the code is the same. |
| issue proof and main-vs-branch regression run (reviewer read, did not rerun) | not-exercised | Reviewer role. Opened ../r3-verifier/repro-branch.txt: A1 header row pressed at clientY 354 (scrollNoWheel 0), A2 footer row at 729 of 1459, A3 backdrop link refused `covered by div` with 0 wheels and 0 mousedowns, matching the Done-when; regression in ../r3-verifier/repro-main.txt. |
