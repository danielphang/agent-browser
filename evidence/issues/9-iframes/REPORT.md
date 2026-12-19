# #9 — snapshot and act inside iframes (same-origin and out-of-process)

Closes #9

## What changed

- `abx snapshot` now lists the content of iframes, nested too: in-process (same-site) frames and out-of-process
  cross-site frames (OOPIFs). Elements in child frame K get refs `fKeN`; main-frame refs stay `eN`. The frame list is
  stored with the snapshot in the agent state.
- `click`, `type`, `hover` and `select` on an `f`-ref route through `Run.ref_tab` to that frame's session, so an
  `f`-ref never reaches the page session. Input is still dispatched on the top-level page (curved trusted mouse path,
  wheel-only scrolling); OOPIF coordinates are offset by the owner `<iframe>`'s content box. Cover checks hit-test in
  the frame's local root, then each owner `<iframe>` up to the top; main's modal guard (#42) also runs up the chain.
- A ref inside a CSS-transformed/zoomed iframe is refused (`not clickable (transformed iframe)`) instead of
  mis-clicking (verifier r1 V1). A frame that vanished gives `stale ref, run snapshot`.
- Captcha/vendor frames are never listed or acted on; a captcha frame nested in an iframe still gives the exit-3
  hand-off. Out-of-process vendor frames are not even attached to.
- New CDP method `DOM.describeNode` (read-only, not page-visible) — on the allowlist, recorded in `DECISIONS.md` and
  `TELLS.md` B13. No `Target.setAutoAttach`.
- Docs: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`. Tests: `abx/tests/test_frames.py` (new),
  `stealth-check/t_abx.py` frames checks with `stealth-check/www/frames.html` + `frame.html`.

## Proof

- Issue proof, integration on the final code (`r4-verifier/integration.txt` lines 73-76): snapshot lists the button and
  field of the same-origin frame (`f1eN`) and of the cross-site OOPIF (`f2eN`); click lands trusted in both; type lands
  in both; nested captcha → exit 3 with its content not listed. 86 PASS, 0 FAIL, 3 not exercised.
- End to end on local pages (`r4-verifier/repro-branch.txt`): 43/43 scenarios OK incl. cover, fold, long, nested,
  hidden, navigation-stale and transform refusals; hover/select in both frame kinds 6/6 (`hover-select-branch.txt`).
- Main vs branch on the same reproduction (`r4-verifier/main-vs-branch.txt`): branch 43/43, main 8/40; main does better
  nowhere.
- Unit suite on the branch at origin/main 0895963, macOS: 384 passed (`rebased-tests.txt`).
- Tests: since the tests commit only 144 added lines in `test_frames.py`; the rebase-time index-only change of four
  `t_abx.py` `ALL_CHECKS` lines and one comment is ruled ACCEPTED in `DECISIONS.md` (r4 verifier).
- Gates of every round: `gates.txt` (last verifier r4: pass; last reviewer r1-review: pass).

## Unproven / not exercised

- The 3 focus/frontmost checks of `t_abx.py` (launch restore, no focus steal, restore after new-tab click): the screen
  was locked in every round-4/review run (`r4-verifier/screen-state*.txt` = `com.apple.loginwindow`). They passed on an
  earlier unlocked run of the pre-rebase branch (`r1-verifier/integration.txt`). The diff does not touch `chrome.py`
  or `act()`/`restore_front`, but OOPIF refs now call `Target.attachToTarget` inside `act()`'s frontmost/restore
  window, so one unlocked `t_abx.py` run on main should confirm them.
- Coordinate translation through transformed iframes is out of scope (refused, not mapped); `abx text` and act-time
  challenge checks inside frames are out of scope (INTENT.md).

## Deferred

- #148 — Follow-up to #9: R1-N1 (DESIGN-abx.md overstates that in-process vendor frames are never read), R1-N2
  (`cli.py` imports page's private `_url`), and the unexercised focus checks.

## Decisions made without you

- New CDP method `DOM.describeNode` (allowlist + TELLS B13), OOPIF discovery via `Target.getTargets` +
  `Target.attachToTarget` without auto-attach (DECISIONS.md, Iframes #9).
- Transformed iframes are refused rather than mapped (DECISIONS.md, verifier r1 V1).
- Rebase merge with main's hover/select/modal/StaticText work (DECISIONS.md, L3-V1) and the ruling of the
  `t_abx.py` index-only test change (L3-V2, ACCEPTED by r4 verifier).
- Merged with two nits and the focus checks deferred to #148 (DECISIONS.md, gatekeeper entry).

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-9-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: 12 new tests in abx/tests/test_frames.py fail before the implementation (no cli.Ref, no frame refs, no frame discovery) | pass | `r1-coder/red.txt` |
| unit suite green (204 passed), incl. CDP allowlist with DOM.describeNode added | pass | `r1-coder/unit.txt` |
| tests untouched after the tests commit: only added lines (one added test, test_action_log_row_names_the_ref, with its own red run) | pass | `r1-coder/tests-diff.txt` |
| issue proof (integration): frames.html with a same-origin iframe and a cross-site out-of-process iframe; snapshot lists inner button+field of both with fKeN refs; click lands in both (isTrusted=true); type lands in both; nested fake-captcha frame -> exit 3 and not listed | pass | `r1-coder/integration.txt` |
| integration regression: full stealth-check/t_abx.py on the final code, 56 PASS 0 FAIL incl. focus checks (screen unlocked) | pass | `r1-coder/integration.txt` |
| main-vs-branch regression run | not-exercised | verifier's job per the workflow; the branch's own full integration suite passes (integration.txt), earlier runs explained in integration-runs.txt |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-9-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": [], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch (54ca754): 204 passed | pass | `r1-verifier/unit.txt` |
| integration stealth-check/t_abx.py on the branch, screen unlocked (screen-state.txt: ghostty front): 56 PASS 0 FAIL incl. the 4 frames checks and focus checks | pass | `r1-verifier/integration.txt` |
| tests untouched after the tests commit 6e65194: diff of abx/tests, t_abx.py, www has only added lines (0 removed); no ruling needed | pass | `r1-verifier/tests-diff.txt` |
| issue proof end to end on local pages (frames.html on 127.0.0.1:8772, cross-site frame on localhost = OOPIF; throwaway Chrome on 9336): snapshot lists inner button+field of both frames with fKeN refs; click and type land in both (frame reports trusted click and typed value); top-frame ref still clicks; nested fake captcha -> exit 3, not listed | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch, same reproduction: origin/main 1ec5375 (repro-main-source.txt) lists no frame content, cannot click/type in frames, and gives exit 0 for the nested captcha; branch does all of it (repro-main.txt vs repro-branch.txt). Full integration on main 52 PASS vs branch 56 PASS, same 52 common checks all PASS on both (integration-main.txt vs integration.txt). Main does better nowhere | pass | `r1-verifier/repro-main.txt` |

Findings:
- **V1** (blocking) On an out-of-process iframe with a CSS transform (v-scaled.html: <iframe style='transform:scale(.5)'> on localhost), `abx click f2e118` (the 'cross button') exits 0 with 'ok' but the frame reports 'cross clicked other trusted=true': the click landed on a different element in the same frame. The in-frame hit test uses the intended local point, not where the dispatched point really lands, and the parent hit test only sees the <iframe>, so neither guard catches it. This is SKILL Severity (b) (success reported for an act on a different element). The coder's C2 (nit, unreproduced) assumed the hit test would mostly refuse; it does not. Same-origin (in-process) scaled frame is fine (its quads are already in top coordinates). — repro-branch/results.json scenario scaled.cross_no_wrong_element; repro-branch/transcript.txt ('abx click f2e118' exit=0, next obs snapshot: 'cross clicked other trusted=true'); page pages/v-scaled.html + pages/v-frame.html?layout=far

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-9-coder-fix", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 reproduced before the fix: scaled cross-site frame, click f2e118 'cross button' exit 0 but frame reports 'cross clicked other' | pass | `rf1-coder/repro-before.txt` |
| new unit test test_click_in_transformed_frame_is_refused (added lines only) is red without the page.py change | pass | `rf1-coder/red-transformed.txt` |
| unit suite green (206 passed) on the final code | pass | `rf1-coder/unit.txt` |
| tests untouched after the tests commit 6e65194: 0 removed/changed lines, 27 added (r1 test + this round's test) | pass | `rf1-coder/tests-diff.txt` |
| V1 fixed in real Chrome: scaled same and cross frames both refused 'not clickable (transformed iframe)', no click sent; full verifier scenario set (proof, cover, fold, long, nested, hidden, nav, tells) all OK | pass | `rf1-coder/repro-after.txt` |
| no over-refusal: translate(40px,20px) iframes under a translateZ(0) wrapper click the right element in both frames; rotate(180deg) (same bounding box size) is refused | pass | `rf1-coder/repro-extra.txt` |
| integration: stealth-check/t_abx.py 56 PASS 0 FAIL incl. focus checks (frontmost com.apple.ScreenSharing, not locked) | pass | `rf1-coder/integration.txt` |
| main-vs-branch regression run | not-exercised | verifier's job; this round's diff only adds a refusal path in Tab.frame_box, reached only for refs inside frames, which main does not support |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-9-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch head d99c4da: 206 passed | pass | `r2-verifier/unit.txt` |
| integration stealth-check/t_abx.py on the branch, screen unlocked (frontmost com.google.Chrome): 56 PASS 0 FAIL incl. frames and focus checks | pass | `r2-verifier/integration.txt` |
| tests untouched after the tests commit 6e65194: 0 removed/changed lines; the fix wave added 20 lines to test_frames.py only; no DECISIONS.md ruling needed | pass | `r2-verifier/tests-diff.txt` |
| issue proof end to end on local pages (frames.html, same-origin + cross-site OOPIF on localhost, throwaway Chrome on 9336): snapshot lists inner button+field of both with fKeN refs; click and type land (trusted); top ref still clicks; nested captcha -> exit 3 and not listed | pass | `r2-verifier/repro-branch.txt` |
| V1 (blocking, r1-verifier) fixed: scale(.5) same/cross frames refused 'not clickable (transformed iframe)', no 'clicked other' anywhere; also refused for variants the fix wave did not test: zoom:.5 on the iframe and on a wrapper, perspective+translateZ (visual scale with a=d=1), the individual `scale` property, a scaled outer iframe (both mid and nested deep refs), a scaled inner iframe (deep refused, unscaled mid still clicks right); translate-only frames still click the right element | pass | `r2-verifier/repro-transforms.txt` |
| main-vs-branch, same 17-scenario reproduction: branch 43/43 OK, main (origin/main 1ec5375, repro-main-source.txt) 8/40 OK, all 8 also OK on the branch (they are vacuous on main: no frame refs); main does better nowhere | pass | `r2-verifier/main-vs-branch.txt` |

### r3-verifier — verifier round 3

gate: `{"gate": "fail", "stage": "issue-9-verify", "round": 3, "role": "verifier", "failed_checks": ["unit suite on the branch rebased onto origin/main 0895963 (merge rule 3): cannot be produced; the rebase stops at the implementation commit 54ca754 with 12 conflict hunks in abx/abx/cli.py (6) and abx/abx/page.py (6) plus README.md, SKILL.md, DECISIONS.md, DESIGN-abx.md. 17 main commits since the base 1ec5375 touch abx/skills/stealth-check (hover #7, select #6, back #106, StaticText refs #66, modal-first snapshot #3, field values #105, --find #107, showModal guard #42). Rebase aborted; branch left at 1697f70"], "not_exercised": ["integration stealth-check/t_abx.py on the rebased branch", "issue proof end to end on local pages, rebased branch", "main-vs-branch regression run on the rebased branch"], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch rebased onto origin/main 0895963 (merge rule 3): cannot be produced; the rebase stops at the implementation commit 54ca754 with 12 conflict hunks in abx/abx/cli.py (6) and abx/abx/page.py (6) plus README.md, SKILL.md, DECISIONS.md, DESIGN-abx.md. 17 main commits since the base 1ec5375 touch abx/skills/stealth-check (hover #7, select #6, back #106, StaticText refs #66, modal-first snapshot #3, field values #105, --find #107, showModal guard #42). Rebase aborted; branch left at 1697f70 | fail | `r3-verifier/rebase-conflicts.txt` |
| unit suite on the un-rebased branch head 1697f70 (base 1ec5375): 206 passed (stale base; does not satisfy merge rule 3) | pass | `r3-verifier/unit-unrebased.txt` |
| integration stealth-check/t_abx.py on the rebased branch | not-exercised | no rebased code exists to run (rebase-conflicts.txt); last run on the stale base is ../r2-verifier/integration.txt (56/56) |
| issue proof end to end on local pages, rebased branch | not-exercised | no rebased code (rebase-conflicts.txt); held on the stale base per ../r2-verifier/repro-branch.txt |
| main-vs-branch regression run on the rebased branch | not-exercised | no rebased code (rebase-conflicts.txt); main 1ec5375 vs branch in ../r2-verifier/main-vs-branch.txt is against a main 17 commits old |
| tests untouched after the tests commit 6e65194 (branch as pushed): 0 removed/changed lines; no DECISIONS.md ruling due this round | pass | `r3-verifier/tests-diff.txt` |

Findings:
- **L3-V1** (should-fix) The rebase is not mechanical: it is a design merge that a coder must do and a verifier then check (doing it here would mean verifying my own code). Main now routes every ref command through on_ref/click_ref(**kw) with press=/text= (hover #7, type text=False #66, select #6 calling self.tab.call(ref, SELECT_JS)), and Tab.cover takes document coordinates (px+sx) while the branch passes top-viewport coordinates and moves input through self.top.click_at. format_snapshot on main gained modal-first ordering, on_screen, --find and _extra values; the branch rewrote walk() for frame keys. If merged naively, f-refs given to hover/select/type would go to the page Tab (wrong frame) or crash on a Ref object, and the post-move re-check in click_node would hit-test the wrong point. — rebase-conflicts.txt; state.txt (main ref call sites; cover call sites main vs branch)
- **L3-V2** (should-fix) The tests commit auto-merges check_frames() AFTER main's check_wait_popup(), whose comment says it must be the last page check because later pages load in the popup's own window; the frames check would then open frames.html in the popup window. Its ALL_CHECKS[51..54] indices also collide with main's caps checks (51, 52) and others (53, 54). — tests-commit-resolution.txt (resolution I made and then discarded with the rebase abort: check_frames moved before check_wait_popup, indices 83-86, ALL_CHECKS length 87)

### rf3-coder — coder round 3

gate: `{"gate": "pass-with-fixes", "stage": "issue-9-coder-fix", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py", "main-vs-branch regression run on the rebased head"], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch rebased onto origin/main 0895963, macOS: 384 passed (merge rule 3) | pass | `rf3-coder/rebased-tests.txt` |
| integration stealth-check/t_abx.py on the rebased head: 86 PASS, 0 FAIL, 3 not exercised (screen locked: focus/frontmost checks NOT EXERCISED, see screen-state.txt), exit 0; frames checks 83-86 pass and the wait-popup check still runs last | pass | `rf3-coder/integration.txt` |
| focus/frontmost checks of t_abx.py | not-exercised | screen locked (com.apple.loginwindow): screen-state.txt; integration.txt lists the 3 NOT EXERCISED lines |
| issue proof (snapshot lists same-origin and out-of-process iframe content; click and type land in both, trusted; captcha frame -> exit 3) on the rebased head | pass | `rf3-coder/integration.txt` |
| tests untouched after the rebased tests commit: 0 removed/changed lines (only added tests); the tests commit itself carries the L3-V2 renumbering vs main, shown in the same file | pass | `rf3-coder/tests-diff.txt` |
| main-vs-branch regression run on the rebased head | not-exercised | verifier's check for the rebased round; the integration run above covers main's own t_abx checks (hover, select, StaticText, modal, back) on the branch, all PASS |

Findings:
- **L3-V1** (should-fix) FIXED. Reproduced: the rebase conflicted in cli.py/page.py as the verifier described, and a naive routing (hover/select sending the ref to self.tab) makes 4 new tests fail (red-naive-merge.txt). Merge: every ref command gets its Tab from Run.ref_tab (cached per command) and passes Ref.node, a plain id; hover and select are supported in frames (select's menu-open check reads the frame's AX tree via Tab.ax_tree); click_node keeps main's press/text flags and post-move re-check, all in page-viewport coordinates with cover converting itself; BLOCKED_JS also runs on each <iframe> up the chain; format_snapshot keeps modal-first (page modals only), --find and values. Real Chrome: hover and select work in both a same-origin and an out-of-process iframe (hover-select-frames.txt 6/6). Run 1 of that repro failed only because my fixture put the select under the hover menu: main's post-move re-check correctly refused (hover-select-frames-run1-layout-shift.txt). — red-naive-merge.txt; unit.txt; hover-select-frames.txt; integration.txt
- **L3-V2** (should-fix) FIXED as the r3-verifier proposed. Reproduced: merging the original tests commit puts check_frames() after check_wait_popup() and reuses ALL_CHECKS[51..54] (repro-L3-V2.txt). Resolution in the rebased tests commit: check_frames before check_wait_popup, indices 83-86, ALL_CHECKS has 87 entries. The four index-only line changes need the rebased round's verifier ruling in DECISIONS.md (the coder must not rule; an entry awaiting that ruling is in DECISIONS.md). — repro-L3-V2.txt; tests-diff.txt; integration.txt

### r4-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "issue-9-verify", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch head c3f41a3, rebased onto origin/main 0895963, macOS: 384 passed | pass | `r4-verifier/unit.txt` |
| integration stealth-check/t_abx.py on c3f41a3: 86 PASS, 0 FAIL, 3 not exercised (screen locked), exit 0; frames checks reported as ALL_CHECKS[83..86] under their own names; main's hover/select/StaticText/modal/back checks all PASS; wait-popup still the last page check | pass | `r4-verifier/integration.txt` |
| focus/frontmost checks of t_abx.py (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt and screen-state-integration.txt show com.apple.loginwindow; integration.txt lines 4, 92, 95 NOT-EXERCISED |
| tests untouched after the tests commit c8b6623: 0 removed/changed lines (144 added lines in test_frames.py only). The rebased tests commit vs the pushed 6e65194 changes 4 index-only lines (ALL_CHECKS[51..54] -> [83..86]) and 1 comment line vs main (11c -> 11d); ruled ACCEPTED by this verifier in DECISIONS.md (L3-V2 closed) (also: tests-commit-interdiff.txt) | pass | `r4-verifier/tests-diff.txt` |
| issue proof end to end on local pages (r2's 17-scenario driver, throwaway Chrome on 9336, frames.html with same-origin + localhost OOPIF): snapshot lists inner button+field of both with fKeN refs, click and type land trusted, top ref still clicks, nested captcha -> exit 3 not listed; plus cover/fold/long/nested/hidden/nav-stale and transform refusals: 43/43 OK (also: repro-branch/results.json, repro-branch/transcript.txt) | pass | `r4-verifier/repro-branch.txt` |
| L3-V1 closure: hover and select on f-refs in a same-origin and an out-of-process iframe route to that frame (hidden item listed only after hover; select gives a trusted change in that frame): branch 6/6, main 0/6 (main lists no frame refs) (also: hover-select-main.txt) | pass | `r4-verifier/hover-select-branch.txt` |
| main-vs-branch regression, same reproduction: branch 43/43 OK, origin/main 0895963 8/40 OK; every scenario OK on main is OK on the branch; main does better nowhere (also: repro-main.txt, repro-main-source.txt) | pass | `r4-verifier/main-vs-branch.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "issue-9-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus/frontmost checks of t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on HEAD 52a4cb0 (already rebased: merge-base = origin/main 0895963), macOS: 384 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests untouched after tests commit c8b6623: 0 removed/changed lines, only additions in abx/tests/test_frames.py (the rebase-time index-only t_abx.py change is ruled ACCEPTED in DECISIONS.md by r4-verifier) | pass | `r1-review/tests-diff.txt` |
| production and test code at HEAD identical to the verified c3f41a3, branch base = origin/main tip (so r4-verifier's runs apply to this diff) | pass | `r1-review/code-identity.txt` |
| issue proof (opened raw file): integration lines 73-76 PASS - snapshot lists same-origin f1eN and cross-site OOPIF f2eN button+field, click trusted=true in both, type lands in both, nested captcha -> exit 3 with captcha content not listed; SUMMARY 86 PASS 0 FAIL 3 not exercised, exit 0 | pass | `r1-review/../r4-verifier/integration.txt` |
| main-vs-branch regression (opened raw file): every scenario True on main is True on the branch; main better nowhere | pass | `r1-review/../r4-verifier/main-vs-branch.txt` |
| focus/frontmost checks of t_abx.py | not-exercised | screen locked (com.apple.loginwindow) in screen-state.txt here and ../r4-verifier/screen-state-integration.txt; integration.txt lines 4, 92, 95 NOT-EXERCISED |
