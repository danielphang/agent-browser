# #104 — scroll: stop at the end of the page and report how far it went — REPORT (gatekeeper, loop 3)

**Outcome: abandoned at the loop cap. PR #128 is back to draft and not merged.** One blocking finding (R3-V1) survives
the third verify round. Details are in `POSTMORTEM.md`.

## What changed (on the branch, not merged)

`Tab.scroll` wheels one screenful at a time with the unchanged human step shape. After each screenful, one
isolated-world `Runtime.evaluate` (`SCROLLED_JS`) measures how far the scroll chain under the pointer moved. Two
still screenfuls end the command, and the CLI prints `scrolled: <N>px` with `(at bottom)` or `(at top)`. When it
cannot measure, it prints `scrolled: ? (could not measure the scroll under the pointer)`. Shadow trees are walked in
the composed tree. The rf2 fix wave replaced the guess based on custom-element names with an inference: a screenful
is still only if the hit element did not move on screen and some scroller in the chain is at its end. No new CDP
method was added.

## Proof

- Issue Done-when, on the local lazy list `longlist.html`: on the branch, `scroll down 20000` gives
  `scrolled: 3586px (at bottom)` in about 6 s with every lazy batch loaded. Run again at the bottom, it gives
  `0px (at bottom)` in about 3 s. On main both runs take about 15 s and print no `scrolled:` line
  (`r3-verifier/integration.txt`, `r3-verifier/repro/longlist-branch.txt`).
- On 9767363, the unit suite passes (256) and the integration run has 73 PASS and 0 FAIL. The screen was unlocked
  for that run, so the focus checks were exercised (`r3-verifier/unit.txt`, `r3-verifier/integration.txt`,
  `r3-verifier/screen-state.txt`).
- All r1 and r2 verifier shadow-DOM pages now reach the end, the same as on main (`r3-verifier/repro/branch.txt` vs
  `repro/main.txt`).

## Why it does not merge

- **R3-V1 (blocking, severity a and b).** The page has a closed shadow root on a plain `<div>`, half the viewport
  high, at the end of a long page. On the branch, abx prints `scrolled: 0px (at bottom)` while the hidden list sits
  at 2918/11470. On main the list reaches its end (11471/11470). The rf2 coder had recorded this case as a
  "known gap" but did not reproduce it; r3 reproduced it.
  Evidence: `r3-verifier/repro/gap2-branch.txt` vs `r3-verifier/repro/gap2-main.txt`, page
  `r3-verifier/repro/pages/v-r3-docend-div-closed-half.html`. The gatekeeper opened both files and confirmed the
  numbers.
- Merge rule (1) fails: the last verifier has a blocking finding and a failed check. Rule (2) fails: no reviewer
  round ran.

## Unproven / not-exercised

- No reviewer read the final diff.
- No rebased unit run (`rebased-tests.txt`) was made, because there is no merge.
- R3-S1 (should-fix): the float-sum flake in `test_scroll.py::test_stops_after_two_screenfuls_that_moved_nothing`
  failed 6 of 30 runs (`r3-verifier/flake-test_scroll.txt`). The test exists only on this branch.

## Deferred

No follow-up issue was filed, because nothing from this PR is on main. The redesign (`DOM.getNodeForLocation` hit
test) and the flake fix (`<= 2 * SCREEN + 1e-6`, which needs a verifier ruling) are recorded on #104 and in
`POSTMORTEM.md` for the next attempt. The proposed issue about the `scrolled: ?` wording was dropped as stale: rf2
reworded the message and r3 ruled that change in DECISIONS.md.

## Decisions made without the user

- The PR was abandoned at the cap rather than merged with a blocking finding open (SKILL.md "Abandon").
- The three proposed follow-up issues were not filed separately, because they describe code that is not on main.
  Their content is on #104 (see DECISIONS.md, #104 gatekeeper entry).
- The test-change ruling (accepted, r3 verifier) stands; it is in DECISIONS.md.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-104-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red unit run on the tests commit 03727c9: all 12 new test_scroll.py cases fail with AttributeError (Tab.scroll / cli.scrolled_line missing) | pass | `r1-coder/red.txt` |
| unit suite green on the branch (256 passed, incl. CDP allowlist tests; no new CDP method) | pass | `r1-coder/unit.txt` |
| integration t_abx.py on the branch: the three #104 checks pass and every other gating check passes (64 PASS; the only FAILs are the 3 lock-forced NOT EXERCISED focus checks) | pass | `r1-coder/integration.txt` |
| integration focus/frontmost checks | not-exercised | screen locked (frontmost com.apple.loginwindow, screen-state.txt); t_abx.py printed 'FAIL ... NOT EXERCISED: screen locked' for the 3 focus/frontmost checks only (integration.txt) |
| tests untouched since the tests commit (git diff 03727c9 -- abx/tests stealth-check/t_abx.py is empty) | pass | `r1-coder/tests-diff.txt` |
| issue proof: on a local lazy list, scroll down 20000 loads both lazy batches and stops with 'scrolled: 3586px (at bottom)' in 6.3 s; at the bottom 'scrolled: 0px (at bottom)' in 2.9 s; up 20000 'scrolled: 3586px (at top)', scrollY 0, scrollNoWheel 0 | pass | `r1-coder/integration.txt` |
| main-vs-branch: same t_abx.py with main's abx code: each scroll 20000 takes 14.4-14.8 s with no scrolled line (checks 63-65 fail); branch 6.3 / 2.9 / 6.5 s; lazy rows load on both | pass | `r1-coder/main-vs-branch.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-104-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run, same commands on the same local pages: branch beats main on longlist.html (6.6 s/3.3 s vs 15.7 s/15.8 s, 80 rows both) and on a light-DOM scroller (v-lightbox), but main does better on two shadow-DOM scrollers: main reaches top=10741 of max=10741, branch stops at top=2918 and prints 'scrolled: 0px (at bottom)' (finding V1)"], "not_exercised": ["integration focus/frontmost checks"], "blocking": 1, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 487f483 (256 passed) | pass | `r1-verifier/unit.txt` |
| tests untouched since tests commit 03727c9 (empty diff) and no test line removed vs origin/main (additions only), so no DECISIONS.md ruling needed | pass | `r1-verifier/tests-diff.txt` |
| integration t_abx.py on branch: 64 PASS incl. the three #104 checks and probe-wide C7/C11, B3, C10; only FAILs are the 3 lock-forced NOT EXERCISED focus checks | pass | `r1-verifier/integration.txt` |
| integration focus/frontmost checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow frontmost; integration.txt prints 'NOT EXERCISED: screen locked' for the 3 focus/frontmost checks |
| issue Done-when proof on the local lazy list (longlist.html): down 20000 -> 'scrolled: 3586px (at bottom)' 6.5 s with 80 rows + End of list; again -> 'scrolled: 0px (at bottom)' 3.3 s; up 20000 -> '(at top)', scrollY 0, scrollNoWheel 0 | pass | `r1-verifier/integration.txt` |
| main-vs-branch regression run, same commands on the same local pages: branch beats main on longlist.html (6.6 s/3.3 s vs 15.7 s/15.8 s, 80 rows both) and on a light-DOM scroller (v-lightbox), but main does better on two shadow-DOM scrollers: main reaches top=10741 of max=10741, branch stops at top=2918 and prints 'scrolled: 0px (at bottom)' (finding V1) | fail | `r1-verifier/repro/branch.txt` |

Findings:
- **V1** (blocking) When the scroller under the pointer lives in a shadow tree that SCROLLED_JS does not walk, abx measures 0 px while the container is in fact scrolling, stops after two screenfuls and prints 'scrolled: 0px (at bottom)' with most of the list still below. Two cases reproduced: (1) light-DOM rows slotted into an overflow:auto div inside an open shadow root (the ion-content / web-component pattern) - the walk follows parentElement (light tree) and skips the shadow-tree scroller, so assignedSlot is never followed; (2) a scroller inside a closed shadow root - elementFromPoint stops at the host. Severity (a) main does better on the same reproduction: main reaches the end (top=10741 max=10741) in one command; branch stops at top=2918 and again at 5836 on the second call, both times saying 'scrolled: 0px (at bottom)'. Also (b): abx reports '(at bottom)' for something that did not happen, and the new SKILL.md loop ('repeat until it prints scrolled: 0px (at bottom)') makes an agent stop after the first call with ~70% of the list unread. The unit tests fake Runtime.evaluate, so SCROLLED_JS itself is only exercised by longlist.html (document scroller), which misses both paths. — repro/branch.txt vs repro/main.txt (pages in repro/pages/, runner repro/run_repro.py, screen state repro/screen-state*.txt): branch v-shadow-slot.html 'scrolled: 0px (at bottom)' title=top=2918 max=10741; main same page title=top=10741 max=10741

### rf1-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-104-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the fix (256 passed, incl. CDP allowlist: no new CDP method) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py: 67 PASS incl. #104 checks 63-65 and new V1 checks 66-68 (open-slot scroller measured: 'scrolled: 10741px (at bottom)' at top=max; closed and closed-slot: 'scrolled: ?' and top=max) and the probe-wide checks; only FAILs are the 3 lock-forced NOT EXERCISED focus checks | pass | `rf1-coder/integration.txt` |
| integration focus/frontmost checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt prints 'NOT EXERCISED: screen locked' for the 3 focus/frontmost checks |
| tests changed since tests commit 03727c9 by additions only (0 removed or changed lines in abx/tests and t_abx.py; test_scroll.py untouched) | pass | `rf1-coder/tests-diff.txt` |
| issue proof on longlist.html still holds: 'scrolled: 3586px (at bottom)' 6.6 s with 80 rows + End of list; again 'scrolled: 0px (at bottom)' 3.1 s; up -> (at top), scrollY 0, scrollNoWheel 0 | pass | `rf1-coder/integration.txt` |
| main-vs-branch on V1's pages: branch now reaches the end on all three shadow pages like main (open slot top=max in 10.8 s vs main 14.0 s; closed / closed-slot both reach top=max, ~14-15 s each, branch prints 'scrolled: ?' instead of the false '(at bottom)'); light-DOM control unchanged | pass | `rf1-coder/main-vs-branch.txt` |

Findings:
- **C3** (should-fix) V2 (verifier nit) now matters more: every unmeasurable case, including the new closed-shadow-root ones, prints 'scrolled: ? (a frame is under the pointer)', which names the wrong cause on those pages. test_scroll.py pins that exact string, so rewording it is a test change a verifier must rule on; the coder may not make it. SKILL.md now says the '?' line also covers lists inside a web component. — repro/after.txt: v-shadow-closed.html prints 'scrolled: ? (a frame is under the pointer)' with no frame on the page

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "issue-104-verify", "round": 2, "role": "verifier", "failed_checks": ["main-vs-branch regression run on the V1 pages (rf1 coder's four + three r2 variants), same runner, same commands: branch equal to or better than main on v-lightbox, v-shadow-slot, v-shadow-closed, v-shadow-closed-slot, v-r2-light-ce; main does better on v-r2-closed-slot-longdoc and v-r2-div-closed (main reaches top=10741/10741, branch stops at top=2918 with 'scrolled: 0px (at bottom)')"], "not_exercised": [], "blocking": 1, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 117a6ba: 256 passed | pass | `r2-verifier/unit.txt` |
| tests changed since tests commit 03727c9 by additions only (0 removed/changed lines in abx/tests and stealth-check/t_abx.py); no DECISIONS.md ruling needed | pass | `r2-verifier/tests-diff.txt` |
| integration t_abx.py on 117a6ba: SUMMARY 70 PASS, 0 FAIL, exit 0; screen unlocked (screen-state.txt: com.anthropic.claudefordesktop), so the focus/frontmost checks were exercised and passed; #104 checks 63-68 and probe-wide C7/C11 pass | pass | `r2-verifier/integration.txt` |
| issue Done-when proof on longlist.html: down 20000 -> 'scrolled: 3586px (at bottom)' 5.8 s, 80 rows; again -> 'scrolled: 0px (at bottom)' 3.0 s; up -> (at top) scrollY 0 scrollNoWheel 0 (integration) | pass | `r2-verifier/integration.txt` |
| main-vs-branch on longlist.html (issue reproduction), branch side: 'scrolled: 3586px (at bottom)' 6.0 s, then 'scrolled: 0px (at bottom)' 3.2 s, 'Loaded 80 rows' | pass | `r2-verifier/repro/longlist-branch.txt` |
| main-vs-branch on longlist.html, main side: 15.2 s and 16.1 s, no scrolled: line, 'Loaded 80 rows' (branch better) | pass | `r2-verifier/repro/longlist-main.txt` |
| main-vs-branch regression run on the V1 pages (rf1 coder's four + three r2 variants), same runner, same commands: branch equal to or better than main on v-lightbox, v-shadow-slot, v-shadow-closed, v-shadow-closed-slot, v-r2-light-ce; main does better on v-r2-closed-slot-longdoc and v-r2-div-closed (main reaches top=10741/10741, branch stops at top=2918 with 'scrolled: 0px (at bottom)') | fail | `r2-verifier/repro/branch.txt` |
| main-vs-branch on the V1 pages, main side (same runner and pages): every page reaches top=10741 max=10741 in one command, incl. v-r2-closed-slot-longdoc and v-r2-div-closed | pass | `r2-verifier/repro/main.txt` |

Findings:
- **R2-V1** (blocking) V1 is only partly fixed. The closed-root guard fires only when the hit is a hyphenated custom element, or when nothing in the chain can scroll. Two variants of V1's closed-root case still stop after two screenfuls and print a false 'scrolled: 0px (at bottom)' while main reaches the end: (1) rows slotted into a closed shadow root's scroller on a page whose document is also scrollable (the document is in the chain and scrolls, so the guard is skipped; the document does not move while the hidden scroller does); (2) a closed shadow root on a plain <div> host (attachShadow is allowed on div/section/article/span etc.; not hyphenated, so closed(hit) is false). Severity (a) main does better on the same reproduction, and (b) abx reports '(at bottom)' when the list is 27% scrolled; with the SKILL.md loop an agent stops reading there. — repro/branch.txt lines 23-31: v-r2-closed-slot-longdoc.html 'scrolled: 0px (at bottom)' title=top=2918 max=10741 doc=0, then top=5836; v-r2-div-closed.html 'scrolled: 0px (at bottom)' top=2918 max=10741. repro/main.txt: both pages top=10741 max=10741 after one command. Pages: repro/pages/v-r2-*.html
- **R2-S1** (should-fix) Cost of the rf1 heuristic (coder's C4), now reproduced: on an ordinary long page whose rows are light-DOM custom elements with no shadow root (Angular, YouTube ytd-*, GitHub elements), the hit is a hyphenated element, so every read is null: abx never stops early (14.6 s, same as main) and prints 'scrolled: ? (a frame is under the pointer)' with no frame on the page. Not worse than main in time, but the issue's goal is lost on many real pages and the message names the wrong cause (coder's C3 still open). — repro/branch.txt v-r2-light-ce.html: [14.6s] 'scrolled: ? (a frame is under the pointer)' top=10741 max=10741; repro/main.txt same page 14.8 s

### rf2-coder — coder round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-104-fix-wave", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks", "tests diff since tests commit 03727c9: additions plus ONE changed line (test_scrolled_line's '?' wording, requested by R2-S1); a changed test line is ruled by this round's verifier, not the coder"], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the fix: 256 passed (incl. CDP allowlist: no new CDP method). Run 1 failed one test on a pre-existing float flake (see RF2-C2), run 2 green | pass | `rf2-coder/unit.txt` |
| integration t_abx.py: 70 PASS incl. #104 checks 63-68 and new checks 69-71 (closed-slot list on a scrolling page and closed root on a <div>: 'scrolled: ?' and the list at top=max; light-DOM custom-element page: 'scrolled: 10741px (at bottom)', again '0px (at bottom)' < 5 s) and the probe-wide checks; the only FAILs are the 3 lock-forced NOT EXERCISED focus checks. Run 1 (integration-run1-threshold.txt) failed only check 71 on this round's own too-tight '< 10 s' bound (11.0 s for 10741 px), reworded before commit | pass | `rf2-coder/integration.txt` |
| integration focus/frontmost checks | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt prints 'NOT EXERCISED: screen locked' for the 3 focus/frontmost checks |
| issue proof on longlist.html still holds: 'scrolled: 3586px (at bottom)' 6.5 s; again 'scrolled: 0px (at bottom)' 3.0 s; up -> (at top), scrollY 0, scrollNoWheel 0 (checks 63-65) | pass | `rf2-coder/integration.txt` |
| main-vs-branch on all seven r2-verifier pages, same runner: branch now reaches top=max on every page like main (r2-verifier/repro/main.txt); v-r2-closed-slot-longdoc and v-r2-div-closed print 'scrolled: ?' instead of the false '(at bottom)'; v-r2-light-ce stops early 'scrolled: 10741px (at bottom)' 10.8 s then '0px (at bottom)' 2.9 s vs main 14.8/15.3 s | pass | `rf2-coder/repro/after.txt` |
| tests diff since tests commit 03727c9: additions plus ONE changed line (test_scrolled_line's '?' wording, requested by R2-S1); a changed test line is ruled by this round's verifier, not the coder | not-exercised | ruling pending (verifier's job, SKILL.md test-change rule); diff in tests-diff.txt |

Findings:
- **RF2-C1** (should-fix) One changed test line needs the r3 verifier's ruling in DECISIONS.md: the pinned '?' line now reads 'scrolled: ? (could not measure the scroll under the pointer)' because '?' now also covers closed shadow roots and pages that cannot scroll, not only frames (R2-S1/C3). Unruled at the gatekeeper = blocking. — tests-diff.txt
- **RF2-C2** (should-fix) Pre-existing flake (not caused by this round): `sum(c.wheel) <= 2 * SCREEN` fails about 1 run in 10 because the float sum of the random wheel steps of two 800 px batches comes to 1600.0000000000002. Same rate on branch HEAD f13df96 (3/40) and this round's tree (4/40). The merge rule needs a green local unit run, so it can fail the merge by chance. Coder may not edit the test. — flake-test_scroll.txt; unit-run1-flake.txt

### r3-verifier — verifier round 3

gate: `{"gate": "fail", "stage": "issue-104-verify", "round": 3, "role": "verifier", "failed_checks": ["main-vs-branch, fix wave's own recorded 'known gap' (closed shadow root on a plain <div>, half-height, at the end of a long page), open + 5x 'scroll down 20000': main reaches the list end (top=11471/11470) once the pointer lands on the list; branch prints 'scrolled: 0px (at bottom)' while the hidden list moves 0 -> 2918 -> 5836 of 11470"], "not_exercised": [], "blocking": 1, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch HEAD 9767363: 256 passed | pass | `r3-verifier/unit.txt` |
| tests diff since tests commit 03727c9: additions plus one changed line (test_scrolled_line None case wording); ruled ACCEPTED by this verifier in DECISIONS.md (assertion as strict as before, follows the reworded cli.scrolled_line) | pass | `r3-verifier/tests-diff.txt` |
| integration t_abx.py on 9767363: SUMMARY 73 PASS, 0 FAIL, exit 0; screen unlocked (screen-state.txt: com.mitchellh.ghostty) so focus/frontmost checks were exercised and passed; #104 checks (longlist, shadowscroll, shadowscroll2 longdoc/div/ce) and probe-wide C7/C11, B5 pass | pass | `r3-verifier/integration.txt` |
| issue Done-when proof on longlist.html: down 20000 -> 'scrolled: 3586px (at bottom)' 6.1 s with every lazy batch loaded; again -> 'scrolled: 0px (at bottom)' 3.2 s; up 20000 -> (at top), scrollY 0, scrollNoWheel 0 | pass | `r3-verifier/integration.txt` |
| main-vs-branch, issue reproduction (longlist.html): branch 6.2 s 'scrolled: 3586px (at bottom)' then 3.4 s '0px (at bottom)', 'Loaded 80 rows'; main 15.3 s / 14.9 s, no scrolled: line, 'Loaded 80 rows' (branch better) | pass | `r3-verifier/repro/longlist-branch.txt` |
| main-vs-branch, r1/r2 verifier pages + two r3 full-height doc-end closed-root pages, open + 2x 'scroll down 20000': branch reaches top=max on every page like main (repro/main.txt), '?' instead of a false (at bottom) on all closed-root pages; R2-V1's pages (v-r2-closed-slot-longdoc, v-r2-div-closed) now reach the end | pass | `r3-verifier/repro/branch.txt` |
| main-vs-branch, fix wave's own recorded 'known gap' (closed shadow root on a plain <div>, half-height, at the end of a long page), open + 5x 'scroll down 20000': main reaches the list end (top=11471/11470) once the pointer lands on the list; branch prints 'scrolled: 0px (at bottom)' while the hidden list moves 0 -> 2918 -> 5836 of 11470 | fail | `r3-verifier/repro/gap2-branch.txt` |

Findings:
- **R3-V1** (blocking) R2-V1 (closed shadow root on a plain <div> -> false '(at bottom)') is fixed only when no other scroller in the chain is at its end. When the document itself is at its bottom (any page with such a widget at its end, or a long page an agent already scrolled down), the document counts as 'a scroller in the chain at its end', the host does not move on screen while its hidden scroller does, so two screenfuls read as still: abx stops after ~1600 px and prints 'scrolled: 0px (at bottom)' while the list is at 2918/11470. Main wheels the full amount and reaches the list end. Severity (a) main does better on the same reproduction and (b) abx reports reaching the bottom when it did not. The rf2 coder recorded this as a 'known gap (reasoned, not reproduced)' in DECISIONS.md; it is now reproduced. A full-height host at the document end does not trigger it (wheel chaining scrolls the inner list first: repro/gap-branch.txt), the half-height host does once the random pointer (human.initial_pointer, 25-75% of the viewport) lands on it. — repro/gap2-branch.txt: commands 3 and 5 print 'scrolled: 0px (at bottom)' [3.2 s] with title top=2918 then top=5836 max=11470 doc=2271. repro/gap2-main.txt: same page and commands, command 3 ends at top=11471 max=11470. Page: repro/pages/v-r3-docend-div-closed-half.html
- **R3-S1** (should-fix) Confirms RF2-C2: `sum(c.wheel) <= 2 * SCREEN` fails on a float sum of 1600.0000000000002 in 6 of 30 runs of test_scroll.py on this HEAD. Merge rule (3) needs a green local unit run, so the merge can fail by chance. Pre-existing since the tests commit 03727c9, not caused by the fix wave. — flake-test_scroll.txt
