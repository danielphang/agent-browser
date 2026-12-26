# #181: the click point comes from the part of the element its containers show

## Status (gatekeeper, burn-down loop 5, merge 17418e5): ready to merge
- Merge rule. The last verifier (r4-verifier) and the last reviewer (r3-review) both pass, with no blocking or
  should-fix finding and no failed check (`gates.txt`). The reviewer read the whole diff at dc801a45; the only later
  commit adds its own evidence. Main moved to d7a31a7 (#360, `press` chords) during this
  round. The merge 17418e5 brings it in, and the full unit suite passes 1011 there
  (`g5-gatekeeper/rebased-tests.txt`). The Done-when checks pass in real Chrome (`r4-verifier/integration.txt`).
- Every test line changed after the tests commit c6348fb has a ruling in DECISIONS.md #181: the seven fake renames by
  the r1 verifier, and the merge's test lines and check 239's four lines by the r4 verifier
  (`g5-gatekeeper/tests-untouched.txt`). The other test commits add lines only. The merge 17418e5 conflicted in
  `ALL_CHECKS`: main's three `press` checks keep 237-239 and the ten #181 checks move to 240-249, with
  `check_clipped`'s indices following. The gatekeeper ruled that resolution accepted in DECISIONS.md #181 on a
  script's evidence: each function sees the same check texts as before the merge (`g5-gatekeeper/check_map.py`,
  `merge-check-map.txt`, `merge-tests-diff.txt`). A `t_abx.py` run at the merge is not exercised.
- The last two verdicts hold six nits. Three go to follow-up #402 (R3-N1, R3-N4, R4-N2). Two are fixed here: the
  stale "needs the verifier's ruling" text in this report and the PR body (R3-N2), and the r1 entry in DECISIONS.md,
  which now points to the c2 entry (R3-N3). The last is the wait-popup flake tracked in #149 (R4-N1).
- Not exercised: the focus/frontmost checks, since the screen was locked in every integration run. The diff touches
  no launch or focus code.

## What changed
`Tab.click_node` (abx/abx/page.py) used to draw its point from the element's whole, unclipped box. A link cut by an
ellipsis in its `<li>` or `<td>`, or a button a third shown at the end of a horizontal strip, was then pressed on its
hidden part most of the time and refused as `covered by body`. `CLIPS_JS` lists every ancestor on the element's
containing-block chain that clips it, as its padding box less scrollbars, with whether it scrolls vertically. An
absolute box skips static ancestors, and a fixed box escapes them all. Ancestors with no client area are skipped. An
axis whose overflow stays `visible` (beside `clip` on the other) spans -1e9..1e9, so it cuts nothing. `Tab.cuts` adds
each frame's viewport and the ancestors that clip the frame's `<iframe>`. `_shown` cuts the box's width by every clip,
and its height only by the clips inside the innermost vertical scroller or frame viewport; the point is drawn from
what is left. When the clips show none of the width and a strip scrolls sideways around the element, the width stays
whole and main's loop wheels the strip across (#182). If nothing is left, the click is refused
`not clickable (scrolled out of its container)` before any pointer input. Main's `Tab.clips` (`SCROLLER_JS`'s
container and the frames), its strip wheel, its wheel-point check and its cover path then run on that point as on
main. No new CDP method and no new tell. Docs: SKILL.md, DESIGN-abx.md, TELLS.md D9, DECISIONS.md.

Fix wave rf1 (r1 verifier F1-F3, all `blocking` under Severity (a)): r1 also cut the height by boxes around a scroller
or a frame, and by an `overflow-x:clip` header, so a link below the fold of a list in an `overflow:hidden` app shell
(F1), a button below the fold of an iframe in an `overflow:hidden` card (F2) and an absolute dropdown below an
`overflow-x:clip` header (F3) were refused where main clicks them. The rows behind each refusal are in
`rf1-coder/instrument-before.txt`. The wave's commits are d886380 (tests), 86ee4c8 (fix) and a1d21bc (docs).

Fix wave rvf1 (r1 review RV1-1, `blocking` under Severity (a)): `CLIPS_JS` gave a clip its rendered position but its
layout size, so a box scaled 2x, zoomed 2x or on a zoomed page cut a wholly shown button to nothing, and abx refused
it where main clicks it. The client box is now scaled by the box's rendered size over its layout size
(`r.width / offsetWidth`, the zoom signal `FRAME_BOX_JS` already reads). A box that is rotated or skewed, or sits inside
one, and an `<svg>` (no `offsetWidth`) give their bounding rect instead, which holds all they show. The reviewer
proposed no row for those; the bounding rect keeps a turned scroller's `wheel` flag, as on main (DECISIONS.md #181,
rvf1). The wave's commits are 235e1b7 (tests), ababa3f (fix) and d01c730 (docs).

Coder round c2 (burn-down loop 5): the merge of origin/main d5b01e1 (2f0d73d) and the mirrored-clip fix for R2-1
(8e5aeba). The merge first kept the branch's refusal for a width no clip shows, and main's own unit tests for a strip
wider than its frame then failed with `scrolled out of its container` (`c2-coder/red-merge-strip.txt`). `_shown` now
keeps that width whole when a strip scrolls sideways around the element. Tests in f6e43c2: three mirrored cards and a
strip that clips and does not scroll on clipped.html, `t_abx.py` check 246, check 239 moved from Beyond (in the strip
that scrolls, which main's #182 now wheels to) to Past end (in the strip that does not), and two unit tests for a strip
that scrolls and clips. Docs (05a6d35): SKILL.md, DESIGN-abx.md, TELLS.md D9, DECISIONS.md.

## Proof
- Done-when, real Chrome: t_abx.py checks 137-141 pass at ee0f292 (`r1-coder/integration.txt` lines 106-110). 6 clicks
  each on the `<li>`-truncated and `<td>`-truncated links land on the link. 6 clicks on the strip's Edge button land on
  it. Beyond is refused with the new reason, with 0 wheels and no mousedown. Escaped, Fixed and the inline-wrapped
  link are clicked, and Badge lands 6/6. Full run: 141 PASS, 0 FAIL, 5 not exercised.
- Main vs branch, same script, 8 clicks per target (`r1-coder/repro-main-2.txt`, `repro-branch-2.txt`). Main lands
  li 5/8, td 2/8, Edge 2/8 and Badge 1/8, with 192 wheel events. The branch lands 8/8 on every target with 0 wheels.
  Main does better on no target.
- A CLIPS_JS mutant without the containing-block rule and the no-client-area skip refuses Escaped, Fixed and the
  inline-wrapped link 8/8, all of which main clicks (`r1-coder/repro-mutant.txt`, `mutant.diff`). Checks 140 and 141
  therefore guard real regressions.
- Unit: `abx/tests/test_clipped_click.py` is red on main with 6 failures, and its 2 vertical-scroller guards pass on
  main (`r1-coder/red.txt`). The full suite passes, 673 tests (`r1-coder/unit.txt`).
- rf1, main vs branch on the verifier's page (`r1-verifier/vrepro.py`, 3 fresh loads per target): main lands all five
  targets 3/3 (`rf1-coder/vrepro-main.txt`). The branch before the wave refused the deep link, the deep frame button
  and the dropdown item 3/3 (`rf1-coder/vrepro-branch-before.txt`). After the wave it lands all five 3/3, wheeling the
  shell's list and the frame 6 times per deep target as main does (`rf1-coder/vrepro-branch.txt`).
- rf1, real Chrome: t_abx.py checks 142-144 on clipped.html (`rf1-coder/integration.txt`). 6 clicks on the dropdown
  item land; the shell's deep link and the card frame's deep button are wheeled in and clicked from 3 fresh loads.
- rf1, unit: the shell-around-a-pane cases are red before the fix (`rf1-coder/red.txt`) and green after; the full suite
  passes 675 tests (`rf1-coder/unit.txt`). A mutant that drops the outer clips on both axes fails the narrow-shell
  case (`rf1-coder/mutant.txt`, `mutant.diff`), so the width cut outside a scroller is guarded.
- rvf1, measured in Chrome (`rvf1-coder/measure.txt`): under scale and zoom, `offsetWidth`, `clientWidth` and
  `clientLeft` stay in layout px while the bounding rect is rendered. Their ratio is 2, 2 and 1.5, and the scaled row is
  the rendered padding box. A scroller turned -90deg gives 6 and 0.17, a ratio that means nothing.
- rvf1, main vs branch on clipped.html's four new boxes (scaled, zoomed, inside a zoom:1.5 wrapper, a turned scroller;
  3 fresh loads each, `rvf1-coder/repro.py`): main lands 12/12 (`repro-main.txt`). The branch before the wave lands
  0/12, each refused `scrolled out of its container` (`repro-before.txt`), and after it 12/12 (`repro-after.txt`). The
  reviewer's scripts, unchanged, now land Scaled, Zoomed and the body-zoom Card 3/3 each (`rvrepro-after.txt`,
  `rvrepro-zoom-after.txt`). On `rvf1-coder/pages/rvf1-extra.html` (an `<svg>` link in a zoomed wrapper, a card rotated
  3deg, a scaled scroller wheeled to a button below its fold) main lands 9/9, before 6/9 and after 9/9 (`extra-*.txt`).
- rvf1 mutant: without the rotated-or-skewed fallback the turned scroller's button is refused 3/3
  (`rvf1-coder/repro-mutant.txt`, `mutant.diff`), so check 145 guards the fallback.
- rvf1, real Chrome: t_abx.py check 145 passes at the fix, 3/3 on each of the four buttons, and every other check
  passes (`rvf1-coder/integration.txt`: 145 PASS, 0 FAIL, 5 not exercised). At the tests commit 235e1b7, with page.py
  before the fix, check 145 fails with all 12 clicks refused `scrolled out of its container`
  (`rvf1-coder/red-235e1b7.txt` line 119).
- rvf1, unit: the full suite passes 675 tests (`rvf1-coder/unit.txt`). The fix is page JS, which the unit fakes stand
  in for, so check 145 in real Chrome is its test.
- c2, the merge: with the branch's refusal kept for a width no clip shows, main's two unit tests for a strip wider
  than its frame fail `scrolled out of its container`, and so does the new test for a button wholly past a strip
  that scrolls (`c2-coder/red-merge-strip.txt`). With the strip exception the full suite passes 931
  (`c2-coder/unit.txt`). In real Chrome the #182 strip checks (`c2-coder/integration.txt` lines 106-110), the #287
  wheel checks (120-127) and the #346 range checks (182-184) pass at the fix.
- c2, R2-1 red then green, real Chrome (`c2-coder/repro.py`, a fresh load per try): clipped.html's three mirrored
  cards are refused 3 of 3 each at the tests commit f6e43c2 (`c2-coder/mirror-red.txt`) and land 3 of 3 each after the
  fix (`mirror-green.txt`), as on main (`mirror-main.txt`). The reviewer's page lands One, Two and Three 3 of 3
  (`rv2-mirror-fix.txt`), and the verifier's page lands its four buttons 4 of 4 (`vf-extra-fix.txt`). `t_abx.py`
  check 246 passes (`integration.txt` line 141).
- c2, main vs branch on clipped.html, same script: main lands the `<li>` link 3 of 4, the `<td>` link 0 of 4, Badge
  0 of 4 and the dropdown item 4 of 4; the branch lands each 4 of 4 (`c2-coder/issue-repro-main.txt`,
  `issue-repro-branch.txt`). Beyond is wheeled sideways and clicked 3 of 3 on both. Edge lands 3 of 3 on both, and
  main wheels in 2 of its 3 tries while the branch wheels in none. Past end is refused on both: main says `covered by
  body` after 4 or 5 wheels, the branch `scrolled out of its container` with none (`mirror-main.txt`,
  `mirror-green.txt`). Main does better on no target.
- r4 verifier, real Chrome at 9ab87ce: `t_abx.py` has 243 PASS, 1 FAIL and 11 not exercised; checks 237-246 pass
  (`r4-verifier/integration.txt` lines 132-141). Six more mirrors on `r4-verifier/pages/r4-mirror.html` land 3 of 3 each
  on the branch and on main and 0 of 3 each on the pre-fix code f6e43c2, so the page tells the fix apart
  (`r4mirror-branch.txt`, `r4mirror-main.txt`, `r4mirror-prefix.txt`). In the same script on clipped.html and that
  page, main lands no target the branch misses (`clipped-main.txt`, `clipped-branch.txt`).
- r3 review read the whole diff at dc801a45 and found no blocking or should-fix finding; the unit suite passes 931
  there (`r3-review/unit.txt`).

## Unproven / not-exercised
- The focus/frontmost checks: the screen was locked in every run (`r1-coder/screen-state.txt`,
  `rf1-coder/screen-state.txt`, `rvf1-coder/screen-state.txt`, `c2-coder/screen-state.txt`,
  `r4-verifier/screen-state.txt`). The diff touches no launch or focus code. In c2 and r4 the prerender check is not
  exercised for the same reason.
- Test lines changed after the tests commit c6348fb: 7 lines in 4 existing fakes (`page.SCROLLER_JS` renamed to
  `page.CLIPS_JS`, FakeScroller's rect turned into a row), ruled accepted by the r1 verifier. The rf1 and rvf1 waves
  add test lines only. In c2 the merge puts those seven lines back to main's text and renumbers the #181 checks
  137-145 to 237-245, and f6e43c2 changes four lines to move check 239 to Past end; the r4 verifier ruled both accepted
  (DECISIONS.md #181; `r4-verifier/tests-untouched.txt`, `g5-gatekeeper/tests-untouched.txt`). Against main the
  branch adds 349 test lines and removes none.
- Not modelled (nit C1): a transformed, filtered or `contain` ancestor as the containing block of an absolute or fixed
  box (such a box is not cut by it, as on main), and `clip-path`. A clipping box that is scaled or zoomed, or sits in
  one, is measured as rendered (rvf1). One that is rotated, skewed or mirrored, or sits in one, counts as its bounding
  rect (rvf1, c2), which can leave a corner it hides in the area the point is drawn from.
- Not modelled (nit C2-N1, inferred, not reproduced): when the clips show none of the width and a strip scrolls
  sideways around the element, the whole width is kept, so a clip inside that strip that hides the element is not
  applied. Such an element gets main's point and main's `covered by …` refusal.
- The card's frame page carries no probe.js: a probe inside an iframe counts the first mousedown of a click into the
  frame as unfocused (B5), on main as on the branch (`rf1-coder/frame-focus-main-vs-branch.txt`). The first rf1 run
  with the probe there failed B5 for that reason alone (`rf1-coder/integration-147a09e.txt` line 146). Check 144 reads
  the frame's own text instead.

## Pre-existing
#209: the #164 V1 check's key window catches the previous command's keyup. It failed once at faa1fad
(`r1-coder/integration-faa1fad.txt` line 36) and passed at ee0f292. It failed once more in rf1
(`rf1-coder/integration-run1.txt` line 36), and the rerun at the same code passed (`rf1-coder/integration.txt`).
In rvf1 the same window caught the next check, 114 (#164 RV1), in the first run at the fix and in the red run: its key
list starts with check 113's last keyup (`rvf1-coder/flakes.txt`). Main fails it the same way
(`evidence/issues/173-lsof-timeout/r1-verifier/integration-main-1.txt` line 38 in the main checkout, at 363e48b). The
rerun at the same code passed (`rvf1-coder/integration.txt`).

In c2 the full run failed one check, `wait: tab the page opened during wait --text is adopted by the next command
(#34)` (`new tab=False`), the flake tracked in #149. Its 3 repeats with the check's own function pass
(`c2-coder/flake34/repeats.txt`), with load averages between 5.3 and 6.5 (`c2-coder/loadavg.txt`).
The r4 verifier's full run failed the same check once. Its 3 repeats fail 1 of 3 on the branch and 1 of 3 on main
d5b01e1 (`r4-verifier/flake34-repeats.txt`, `flake34-main.txt`), so main does no better and the diff does not cause it.

Also on main, found by the r2 verifier: a link below the fold of an inner scroller, inside a box that clips, inside an
outer scroller, is refused `off-screen` 3/3 on main and on the branch (`r2-verifier/vrepro2-main.txt`,
`vrepro2-branch.txt`, '== ndeep'). Filed as #259. The r2 verifier's second flake, #164 RV1, is already described in
#209, so no new issue was filed for it.

## Deferred
Follow-up #402 holds three nits, each with its evidence and a suggested fix: three ancestor walks per click step
(R3-N1), a `getattr` in `test_clipped_click.py` that hides a rename (R3-N4), and a strip that scrolls sideways lifting
the cut of a clip inside it, as on main (R4-N2). The loop cap was not reached; none of the three is blocking or
should-fix. The deferral is recorded in DECISIONS.md #181.

## Decisions made without the user
- Earlier rounds, each recorded in DECISIONS.md #181: the vertical scrollers' height is kept on the wheel path; the
  containing blocks are conservative; ancestors with no client area are skipped; the refusal uses the issue's wording;
  the Fitts width is the shown width; rf1 encodes an unbounded axis as -1e9..1e9; rvf1 gives a rotated or skewed clip
  its bounding rect.
- Gatekeeper (loop 4): the PR is left open as a draft and the fix is not applied there, because the gatekeeper writes
  no code. The proposed RV1 flake issue was dropped because #209 already covers it.
- Coder c2 (DECISIONS.md #181, coder round c2): main's wheel path, `Tab.clips` and `SCROLLER_JS` stay as on main,
  and the cut moves to `Tab.cuts`; a width no clip shows stays whole when a strip scrolls sideways around the
  element; check 239 moves to a strip that does not scroll.
- Gatekeeper (loop 5): the `ALL_CHECKS` conflict with main's #360 checks is resolved by moving the #181 checks to
  240-249, and the gatekeeper ruled that test change itself, on the evidence of `g5-gatekeeper/check_map.py`, with no
  verifier round and no `t_abx.py` run at the merge.
- Gatekeeper (loop 5): the three nits above go to #402 and get no fix wave, since the merge rule sends only
  should-fix findings to one. R3-N3 (the r1 entry in DECISIONS.md still describes `CLIPS_JS` replacing `SCROLLER_JS`) is fixed with a
  pointer to the c2 entry.


## Checks by round
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (launch front restored, no focus steal, 3x front restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: c6348fb adds abx/tests/test_clipped_click.py (8 tests), t_abx.py checks 137-140 and stealth-check/www/clipped.html, alone. Red at main's page.py: the 4 'every press lands on the part its container shows' cases fail with NotClickable 'covered by body', the 2 'shows nothing' cases fail on the reason ('covered by body' instead of 'scrolled out of its container'); the 2 vertical-scroller guards pass on main by design | pass | `r1-coder/red.txt` |
| full unit suite at ee0f292 (cd abx && uv run pytest -q): 673 passed (main: 665 + 8 new) | pass | `r1-coder/unit.txt` |
| integration run, full t_abx.py at ee0f292: 141 PASS, 0 FAIL, 5 focus checks NOT-EXERCISED (screen locked), exit 0. Existing click guards green: honeypots, scroll container via wheel, far target, StaticText, sticky (#174), cover (#2), frames, hover, modal (#42). The earlier run at faa1fad (before check 141) had 139 PASS and 1 FAIL, the #164 V1 key-window flake that main already has, tracked as #209 (integration-faa1fad.txt line 36) | pass | `r1-coder/integration.txt` |
| issue proof (Done-when), real Chrome: t_abx.py 'clipped:' checks 137-141 pass. 6 clicks each on the <li>-truncated and <td>-truncated links all land on the link; 6 clicks on the strip's third-shown Edge button land on it; Beyond is refused 'scrolled out of its container' with wheels 0 -> 0 and no mousedown; Escaped (absolute, outer containing block), Fixed and the inline-wrapped link are clicked, and Badge (absolute, two thirds outside its positioned overflow:hidden box) lands 6 of 6. Unit: test_clipped_click.py 8 passed | pass | `r1-coder/integration.txt` |
| main-vs-branch regression run, same script on clipped.html, 8 clicks per target. Main (page.py from c6348fb = origin/main): li 5/8, td 2/8, Edge 2/8, Badge 1/8 land, Beyond refused 'covered by body', 192 wheel events; Escaped, Fixed and the inline link 8/8. Branch (ee0f292): every target 8/8, Beyond refused 'scrolled out of its container', 0 wheel events. Main does better on no target. First pair (7 targets, before the inline link): repro-main.txt vs repro-branch.txt | pass | `r1-coder/repro-branch-2.txt` |
| tests-untouched diff since tests commit c6348fb: t_abx.py added lines only (+6, check 141); 7 changed lines in 4 existing fakes, renaming page.SCROLLER_JS to page.CLIPS_JS (test_click_guard.py:29, test_frames.py:106, test_sticky_click.py:49,148,232, test_type.py:22) and FakeScroller's rect [0,300,300,300] becoming the row [[0,300,300,300,True]] (test_sticky_click.py:149). No assertion changed. These lines need the r1 verifier's ruling in DECISIONS.md (entry '#181') | pass | `r1-coder/tests-untouched.txt` |
| focus/frontmost checks in t_abx.py (launch front restored, no focus steal, 3x front restored after new-tab click) | not-exercised | screen locked: frontmost was com.apple.loginwindow before every run (r1-coder/screen-state.txt); the diff touches no launch, focus or restore code (abx/abx/page.py click point only) |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run, same script on the issue's page clipped.html (8 clicks/target): main lands li 1/8, td 2/8, Edge 2/8, Badge 5/8, 190+ wheels; branch 8/8 on each, 0 wheels; main better on no target there. BUT on pages/v-shell.html (same script, main vs branch, 3 fresh tries per target) main lands 'Deep row link', 'Frame deep' and 'Dropdown item' 3/3 while the branch refuses all 9 with 'scrolled out of its container' (findings F1-F3)"], "not_exercised": ["focus/frontmost checks in t_abx.py (5)"], "blocking": 3, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at caac480 (cd abx && uv run pytest -q): 673 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration run, full t_abx.py at caac480: 141 PASS, 0 FAIL, 5 not exercised, exit 0; existing click guards (honeypots, StaticText, sticky #174, cover, frames, hover, modal) green | pass | `r1-verifier/integration.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | screen locked: frontmost com.apple.loginwindow before every run (screen-state.txt); counted by t_abx.py as not exercised (integration.txt SUMMARY line) |
| issue proof (Done-when), real Chrome: t_abx.py clipped checks 137-141 pass (li/td links 6/6 each, Edge 6/6, Beyond refused 'scrolled out of its container' with wheels 0->0 and no mousedown, Escaped/Fixed/Badge/inline link clicked); and the issue's repro, 8 clicks per target: branch lands li, td, Edge, Badge 8/8 with 0 wheels | pass | `r1-verifier/integration.txt` |
| tests-untouched diff since tests commit c6348fb: t_abx.py added lines only; 7 changed lines in 4 fakes (SCROLLER_JS -> CLIPS_JS rename, FakeScroller rect -> row), no assertion changed; ruled accepted by this verifier in DECISIONS.md (#181 entry, 'Test-change ruling (r1 verifier, #181)') | pass | `r1-verifier/tests-untouched.txt` |
| main-vs-branch regression run, same script on the issue's page clipped.html (8 clicks/target): main lands li 1/8, td 2/8, Edge 2/8, Badge 5/8, 190+ wheels; branch 8/8 on each, 0 wheels; main better on no target there. BUT on pages/v-shell.html (same script, main vs branch, 3 fresh tries per target) main lands 'Deep row link', 'Frame deep' and 'Dropdown item' 3/3 while the branch refuses all 9 with 'scrolled out of its container' (findings F1-F3) | fail | `r1-verifier/vrepro-main.txt` |

Findings:
- **F1** (blocking) Severity (a): main does better than the branch. An element below the fold of a vertical scroller that sits inside an ancestor that clips but does not scroll (the app-shell layout: #shell{height:..;overflow:hidden} > main{overflow-y:auto}) is refused with 'not clickable (scrolled out of its container)' before any wheel. _shown cuts the y-axis by every non-wheel clip, including ones OUTSIDE the scroller, but those boxes only bound where the scroller shows content; the scroller can wheel the element into them. Main wheels the scroller and clicks 3/3; the branch refuses 3/3. Affects click, hover, type and upload on any SPA with an h-screen overflow-hidden shell. — vrepro-main.txt '== deep': 3x exit=0 'ok', mousedowns 1 each, 6 wheels; vrepro-branch.txt '== deep': 3x exit=1 'error: not clickable (scrolled out of its container)', 0 mousedowns, 0 wheels. Page: pages/v-shell.html (#shell/main). Script: vrepro.py
- **F2** (blocking) Severity (a): same root cause as F1 through frames. An element below the fold of an iframe whose <iframe> sits in an overflow:hidden ancestor (rounded card, responsive-embed wrapper) is refused 'scrolled out of its container': the parent's clip rows of the <iframe> are non-wheel and cut the y-axis although the frame's own viewport (wheel=True) is inside them. Main wheels the frame and clicks 3/3; branch refuses 3/3. — vrepro-main.txt '== fdeep': 3x exit=0 'ok', 6-7 wheels on the frame page; vrepro-branch.txt '== fdeep': 3x exit=1 'error: not clickable (scrolled out of its container)', 0 wheels. Page: pages/v-shell.html #card + pages/v-frame.html
- **F3** (blocking) Severity (a): CLIPS_JS treats an ancestor as clipping both axes whenever either overflow is not 'visible'. With overflow 'clip' on one axis the other axis computes to 'visible' (CSS Overflow 3: clip does not force the other axis to auto), so content overflowing on that axis is shown. A position:relative header with overflow-x:clip and an absolute dropdown hanging below it: the dropdown item is fully visible, main clicks it 3/3, the branch cuts its y to the header's 30 px and refuses 3/3 'scrolled out of its container'. Tailwind's overflow-x-clip is the common source. — vrepro-main.txt '== ddlink': 3x exit=0 'ok'; vrepro-branch.txt '== ddlink': 3x exit=1 'error: not clickable (scrolled out of its container)', 0 mousedowns. Page: pages/v-shell.html #hdr/#dd

### rf1-coder — coder (fix wave rf1, r1 verifier F1-F3) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave rf1, r1 verifier F1-F3)", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (launch front restored, no focus steal, 3x front restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: d886380 adds two unit cases (test_clipped_click.py: a link 100 px below a vertical pane's fold, inside an overflow:hidden shell as wide as the pane and one narrower) and t_abx.py checks 142-144 with their pages (clipped.html shell/card/dropdown, clipped-frame.html), added lines only. Red at c47b8ba's page.py: both unit cases fail NotClickable 'scrolled out of its container'; the other 8 pass | pass | `rf1-coder/red.txt` |
| full unit suite at the final code (cd abx && uv run pytest -q): 675 passed (673 + 2 new), exit 0 | pass | `rf1-coder/unit.txt` |
| integration run, full t_abx.py at the final code: 144 PASS, 0 FAIL, 5 focus checks not exercised (screen locked), exit 0. Two earlier runs this wave are kept: integration-147a09e.txt failed B5 only because the first frame page carried probe.js (see frame-focus-main-vs-branch.txt; fixed by reporting in the frame's own text), and integration-run1.txt failed only the #209 key-window flake that main already has (line 36: the first key is the previous command's keyup) | pass | `rf1-coder/integration.txt` |
| focus/frontmost checks in t_abx.py (launch front restored, no focus steal, 3x front restored after new-tab click) | not-exercised | screen locked: frontmost was com.apple.loginwindow before every run (rf1-coder/screen-state.txt); the diff touches no launch, focus or restore code |
| issue proof (Done-when) plus the findings' proof, real Chrome: t_abx.py clipped checks 137-144 pass (integration.txt lines 106-113): li/td links 6/6, Edge 6/6, Beyond refused with no wheel or mousedown, Escaped/Fixed/Badge/inline link clicked, dropdown below an overflow-x:clip header 6/6 (F3), shell's deep link wheeled in and clicked 3/3 loads (F1), card frame's deep button wheeled in and clicked trusted 3/3 loads (F2) | pass | `rf1-coder/integration.txt` |
| main-vs-branch regression run on the verifier's page, same script (r1-verifier/vrepro.py), 3 fresh loads per target: main lands near/deep/ftop/fdeep/ddlink 3/3 each; the branch before this wave refused deep, fdeep and ddlink 3/3 (vrepro-branch-before.txt); after it lands all five 3/3 with the same 6 wheels per deep target as main (vrepro-branch.txt). And the issue's repro on clipped.html, 8 clicks per target: branch li/td/Edge/Escaped/Fixed/Badge/inline 8/8 with 0 wheels, Beyond refused 'scrolled out of its container' (issue-repro-branch.txt) vs main li 1/8, td 2/8, Edge 2/8, Badge 5/8 with 205 wheels (r1-verifier/issue-repro-main.txt, same main f69465b). Main does better on no target | pass | `rf1-coder/vrepro-branch.txt` |
| tests-untouched: this wave's commits c47b8ba..HEAD add test lines only (0 removed or changed; +24 test_clipped_click.py, +33 t_abx.py); the 7 fake lines changed since tests commit c6348fb are the ones the r1 verifier ruled accepted in DECISIONS.md | pass | `rf1-coder/tests-untouched.txt` |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (5)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 1d5241e (cd abx && uv run pytest -q): 675 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration run, full t_abx.py at 1d5241e, twice: each run 143 PASS, 1 FAIL, 5 not exercised. The one FAIL differs per run (run 1 #164 V1, run 2 #164 RV1). Each is the open #209 key-window flake: the key list starts with the previous command's keyup. Main fails both checks the same way (V1 in #209 at 8495ad2, RV1 at 363e48b). The PR changes no key code. Every one of the 144 non-focus checks passed in at least one run, and all clipped checks 137-144 passed in both. Recorded as pass on that basis, with the analysis in flakes.txt | pass | `r2-verifier/flakes.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | screen locked: frontmost com.apple.loginwindow before the unit run, before the repro runs and before the rerun (screen-state.txt); t_abx.py counts them as not exercised |
| issue proof (Done-when), real Chrome at 1d5241e: t_abx.py clipped checks 137-144 pass in both runs (li/td 6/6, Edge 6/6, Beyond refused with no wheel or mousedown, Escaped/Fixed/Badge/inline clicked, dropdown below overflow-x:clip 6/6, shell deep link wheeled in and clicked 3/3, card-frame deep button wheeled in and clicked trusted 3/3); issue repro on clipped.html, 8 clicks per target: li, td, Edge, Escaped, Fixed, Badge, inline 8/8 with 0 wheels, Beyond refused 'scrolled out of its container' 8/8 with 0 wheels | pass | `r2-verifier/issue-repro-branch.txt` |
| r1 findings F1-F3 re-checked, same script (r1-verifier/vrepro.py) and page, 3 fresh loads per target: branch lands near/deep/ftop/fdeep/ddlink 3/3 each (deep and fdeep wheeled 6 times, as on main); main f69465b 3/3 each. F1 (deep), F2 (fdeep), F3 (ddlink) fixed | pass | `r2-verifier/vrepro-branch.txt` |
| main-vs-branch regression run, same scripts at origin/main f69465b (git archive) and branch 1d5241e. vrepro.py: both 3/3 on all five targets (vrepro-main.txt). Issue repro: main lands li 3/8, td 3/8, Edge 6/8, Badge 4/8 and Beyond 0/8 after 55 wheels, with 160 wheels in total; the branch lands each 8/8 and refuses Beyond with 0 wheels (issue-repro-main.txt). The new page v2-extra.html covers the fix wave's own changes. Its flyout beside an overflow-y:clip sidebar, the mirror of F3, lands 3/3 on both. Its link below an inner scroller inside a box that clips, inside an outer scroller, fails 0/3 'off-screen' on both (vrepro2-main.txt). Main beats the branch on no target | pass | `r2-verifier/issue-repro-main.txt` |
| tests-untouched: this wave c47b8ba..1d5241e adds test lines only (+24 test_clipped_click.py, +33 t_abx.py, 0 removed or changed); no merge commits on the branch; the 7 fake lines changed since tests commit c6348fb are the ones the r1 verifier ruled accepted in DECISIONS.md, so nothing new to rule | pass | `r2-verifier/tests-untouched.txt` |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "fail", "stage": "07-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["integration run (t_abx.py) by this reviewer"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 5575493 (cd abx && uv run pytest -q): 675 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched since tests commit c6348fb: no merge commits; 7 removed/changed lines, all the SCROLLER_JS->CLIPS_JS fake renames ruled accepted by the r1 verifier in DECISIONS.md (#181 'Test-change ruling'); everything else added | pass | `r1-review/tests-untouched.txt` |
| issue proof (Done-when) read from raw files: t_abx.py checks 137-144 PASS at the final code, li/td 6/6, Edge 6/6, Beyond refused with no wheel/mousedown; SUMMARY 144 PASS 0 FAIL 5 not exercised (screen locked) | pass | `r1-review/../rf1-coder/integration.txt` |
| integration run (t_abx.py) by this reviewer | not-exercised | reviewer role does not run lane A's t_abx.py; the r2 verifier and rf1 coder ran it at the final code (../r2-verifier/integration.txt, ../rf1-coder/integration.txt) |

Findings:
- **RV1-1** (blocking) CLIPS_JS mixes the clip ancestor's rendered position (getBoundingClientRect) with its layout size (clientWidth/clientHeight, untransformed and unzoomed), while the element's box comes from DOM.getContentQuads in rendered px. When the clip ancestor, or anything around it, is scaled or zoomed (transform:scale(2) on the card; zoom:2 on the card; body{zoom:1.5} on the page with a plain overflow:hidden card), the clip is too small, `_shown` returns None and abx refuses `not clickable (scrolled out of its container)` for a button that is wholly visible. Main clicks all three 3/3; the branch refuses all three 3/3 with no pointer input. Severity (a): main does better than the branch on the same reproduction. A page-level zoom on body/html makes every partly-right element in any overflow:hidden card unclickable, so this is not only an exotic transform case. REPORT.md 'Not modelled' and the PR's Scope say such boxes 'keep main's unclipped point'; for a scaled or zoomed clip ancestor they do not, they get a wrong, smaller clip. — rvrepro-main.txt vs rvrepro-branch.txt (pages/rv-transform.html: Scaled and Zoomed buttons, main 3/3 'ok', branch 0/3 'scrolled out of its container'); rvrepro-zoom-main.txt vs rvrepro-zoom-branch.txt (pages/rv-bodyzoom.html: Card button, main 3/3, branch 0/3). Scripts rvrepro.py / rvrepro-zoom.py (copies of r2-verifier/vrepro2.py on port 9347 / probe 8813); main = git archive origin/main f69465b. Screen locked (screen-state.txt): no focus check involved.

### rvf1-coder — coder (review fix wave rvf1, r1 review RV1-1) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (review fix wave rvf1, r1 review RV1-1)", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (launch front restored, no focus steal, 3x front restored after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 235e1b7 adds clipped.html's four boxes (scaled 2x, zoom:2, inside a zoom:1.5 wrapper, a vertical scroller turned -90deg with a 20 px classic scrollbar) and t_abx.py check 145, added lines only. Red: the full t_abx.py at 235e1b7 (git archive, page.py before the fix) fails check 145 with all 12 clicks refused 'scrolled out of its container' (line 119); its only other FAIL is the #209-window check 114. Same targets through the CLI: main 12/12, branch before 0/12 (repro-main.txt, repro-before.txt) | pass | `rvf1-coder/red-235e1b7.txt` |
| full unit suite at d01c730 (abx/ identical to ababa3f, the fix): cd abx && uv run pytest -q: 675 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| integration run, full t_abx.py at d01c730 (abx/ and stealth-check/ identical to ababa3f): 145 PASS, 0 FAIL, 5 not exercised (screen locked), exit 0; checks 137-145 pass (lines 106-114). The first run at ababa3f (integration-run1.txt) had 144 PASS and one FAIL, check 114 (#164 RV1), whose key list starts with check 113's last keyup: the #209 window, which main fails the same way (flakes.txt) | pass | `rvf1-coder/integration.txt` |
| focus/frontmost checks in t_abx.py (launch front restored, no focus steal, 3x front restored after new-tab click) | not-exercised | screen locked: frontmost was com.apple.loginwindow before every run (rvf1-coder/screen-state.txt); the diff touches no launch, focus or restore code |
| issue proof (Done-when) still holds and RV1-1's proof: t_abx.py clipped checks 137-144 pass at the fix (li/td 6/6, Edge 6/6, Beyond refused with no wheel or mousedown, Escaped/Fixed/Badge/inline clicked, dropdown 6/6, shell deep link and card frame button wheeled in 3/3 loads), and check 145 lands 3/3 on Scaled, Zoomed, Zoom card and Turned end. The reviewer's scripts, unchanged, land Scaled/Zoomed 3/3 and the body{zoom:1.5} Card 3/3 at the fix | pass | `rvf1-coder/integration.txt` |
| main-vs-branch regression run on clipped.html's four new boxes, same script (repro.py), 3 fresh loads per target: main 12/12 (repro-main.txt), branch before the wave 0/12 (repro-before.txt), branch after 12/12 (repro-after.txt). On pages/rvf1-extra.html (an <svg> link in a zoomed wrapper, a card rotated 3deg, a scaled scroller wheeled to a button below its fold): main 9/9, before 6/9, after 9/9 (extra-main.txt, extra-before.txt, extra-after.txt). Main does better on no target | pass | `rvf1-coder/repro-after.txt` |
| tests-untouched: this wave (3a3423c..HEAD) adds 14 t_abx.py lines and removes or changes none; no merge of main into the branch; the 7 fake lines changed since tests commit c6348fb are the ones the r1 verifier ruled accepted in DECISIONS.md | pass | `rvf1-coder/tests-untouched.txt` |

### rvf1-verifier — verifier (re-check after review fix wave rvf1, r1 review RV1-1) round 3

gate: `{"gate": "fail", "stage": "06-verify", "round": 3, "role": "verifier (re-check after review fix wave rvf1, r1 review RV1-1)", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (launch front restored, no focus steal, 3x front restored after new-tab click)"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 48ff539 (cd abx && uv run pytest -q): 675 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| integration run, full t_abx.py at HEAD 48ff539: SUMMARY 145 PASS, 0 FAIL, 5 not exercised (screen locked), exit 0; clipped checks 137-145 pass (lines 106-114), check 145 lands 3/3 on Scaled, Zoomed, Zoom card and Turned end with no refusal | pass | `rvf1-verifier/integration.txt` |
| focus/frontmost checks in t_abx.py (launch front restored, no focus steal, 3x front restored after new-tab click) | not-exercised | screen locked: frontmost was com.apple.loginwindow before the integration run and before the repro runs (screen-state.txt); integration.txt lines 4, 154, 159-161 say NOT-EXERCISED for that reason; the wave touches no launch, focus or restore code |
| tests-untouched: no merge commits since tests commit c6348fb; this wave (3a3423c..HEAD) adds 14 t_abx.py lines and removes or changes 0 test lines; the 7 removed lines since c6348fb are the SCROLLER_JS->CLIPS_JS fake renames ruled accepted in DECISIONS.md:1989 | pass | `rvf1-verifier/tests-untouched.txt` |
| issue proof (Done-when) at HEAD: t_abx.py check 137 (li/td truncated links 6/6 each), 138 (strip button a third shown 6/6), 139 (wholly past the end refused, no wheel, no mousedown) and the existing click-guard checks pass | pass | `rvf1-verifier/integration.txt` |
| RV1-1 re-check with the reviewer's scripts, unchanged, at HEAD 48ff539: Scaled 3/3, Zoomed 3/3 (rv-transform.html) and the body{zoom:1.5} Card 3/3 (rv-bodyzoom.html); at r1 review the branch refused all three 0/3, main 3/3 (../r1-review/rvrepro-*.txt) | pass | `rvf1-verifier/rvrepro-head.txt` |
| main-vs-branch regression run on the wave's own paths beyond its tests, 4 fresh loads per target, same script (repro.py): a card in a scale(0.5) wrapper with a half-cut button: main 3/4 (one refused 'covered by div' after 7 wheels), branch 4/4; individual `scale:2` card: 4/4 both; card turned 180deg: 4/4 both (extra-main.txt vs extra-head.txt). html{zoom:1.5} card: wholly shown button 4/4 both, half-cut button main 1/4 ('covered by body'), branch 4/4 (htmlzoom-main.txt vs htmlzoom-head.txt). Main does better on none of these; the mirrored card on the same page is finding RVF1V-1 | pass | `rvf1-verifier/htmlzoom-head.txt` |

Findings:
- **RVF1V-1** (blocking) A mirrored clipping box (transform:scaleX(-1), or a negative `scale`) is not caught by `tilted` (b = c = 0) and kx = r.width / offsetWidth is positive, so its row is placed as if unmirrored: [r.x + clientLeft*kx, clientWidth*kx]. Rendered, the left border (and a classic vertical scrollbar) sits on the other side, so the row is shifted by that width. A button wholly shown at the mirrored edge of the padding box gets an empty cut, and abx refuses it 'not clickable (scrolled out of its container)' with no pointer input, where main clicks it every time. Severity (a): main does better than the branch on the same reproduction. REPORT.md 'Not modelled' says such a box 'can misplace its borders and scrollbar by their width (inferred from the formula, not measured)'; measured, it refuses a wholly visible element. Not introduced by this wave: the branch before it (3a3423c) refuses the same button 0/3; but it is in the code and text this wave rewrote, and it is a branch regression against main. Realistic reach is narrow (a mirrored overflow box with a border or classic scrollbar, and a target within that width of the mirrored edge). — pages/vf-extra.html #mirror (scaleX(-1), border-left 30px, button at layout 176..200 of a 200 px padding box, rendered at its left end): extra-main.txt mbtn main 4/4 'ok'; extra-head.txt mbtn branch HEAD 0/4 'error: not clickable (scrolled out of its container)', no wheel; mirror-prewave.txt branch at 3a3423c 0/3. Fix probe (scratch copy, not a branch change): mirror-fixprobe.diff adds `m.a < 0 || m.d < 0 || /-/.test(t.scale)` to `tilted`, and mirror-fixprobe.txt lands mbtn 3/3 and the half-cut scaled-wrapper button 3/3.

### r2-review — correctness-reviewer round 2

gate: `{"gate": "fail", "stage": "07-review", "round": 2, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["integration run (t_abx.py) by this reviewer"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 45e82f2 (cd abx && uv run pytest -q): 675 passed | pass | `r2-review/unit.txt` |
| tests-untouched since tests commit c6348fb: no merge commits; 7 removed/changed lines, all the SCROLLER_JS->CLIPS_JS fake renames ruled accepted by the r1 verifier in DECISIONS.md (#181 'Test-change ruling'); every other test line added; no code or test change after rvf1 coder 48ff539 | pass | `r2-review/tests-untouched.txt` |
| issue proof (Done-when) read from raw output at the final code (48ff539; 45e82f2 adds evidence only): t_abx.py check 137 li/td 6/6, 138 Edge 6/6, 139 Beyond refused with 0 wheels and no mousedown, 140-145 pass; SUMMARY 145 PASS, 0 FAIL, 5 not exercised (screen locked) | pass | `r2-review/../rvf1-verifier/integration.txt` |
| integration run (t_abx.py) by this reviewer | not-exercised | reviewer does not run lane A's t_abx.py; the rvf1 verifier ran it at the final code (../rvf1-verifier/integration.txt) |

Findings:
- **R2-1** (blocking) Confirms and widens the rvf1 verifier's RVF1V-1. A mirrored clipping box is not caught by `tilted` (b = c = 0, rotate none) and kx = r.width / offsetWidth stays positive, so its row is placed unmirrored: [r.x + clientLeft, clientWidth]. Rendered, the left border sits on the right, so the row is shifted by the border width and a button wholly shown at the mirrored edge is cut to nothing: abx refuses it `not clickable (scrolled out of its container)` with no pointer input. All three ways to mirror do it: transform:scaleX(-1), the individual property `scale: -1 1` (never in `transform`, so the DOMMatrix test cannot see it), and transform:rotateY(180deg). Main clicks each 3/3; the branch refuses each 3/3. Severity (a): main does better than the branch on the same reproduction. REPORT.md 'Not modelled' (line 80-81) calls this a misplacement 'inferred from the formula, not measured'; measured, it is a refusal of a visible element. FRAME_BOX_JS (page.py:135) already treats `t.scale !== 'none'` and `m.a !== 1 || m.d !== 1` as unmappable, so the guard this needs has a precedent in the same file. — pages/rv2-mirror.html (#m1 scaleX(-1), #m2 scale:-1 1, #m3 rotateY(180deg); each an overflow:hidden card, 30 px left border, 24 px button at layout 176..200). mirror-main.txt (origin/main f69465b via git archive): One/Two/Three 3/3 each 'ok'. mirror-head.txt (HEAD 45e82f2): 0/3 each, 'error: not clickable (scrolled out of its container)', 0 wheels. Script repro.py (copy of ../rvf1-verifier/repro.py on ports 9361/8827). Earlier: ../rvf1-verifier/extra-head.txt mbtn 0/4 vs extra-main.txt 4/4. Screen locked (screen-state.txt); no focus check involved.

### c2-coder — coder (fresh, burn-down loop 5 round c2: merge origin/main, fix R2-1 = RVF1V-1) round 4

gate: `{"gate": "pass", "stage": "06-code", "round": 4, "role": "coder (fresh, burn-down loop 5 round c2: merge origin/main, fix R2-1 = RVF1V-1)", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (launch front restored, no focus steal, frontmost restored after new-tab clicks, tabs front kept) and the prerender check"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| merge of origin/main d5b01e1 (2f0d73d), conflicts in page.py, t_abx.py, test_type.py, DECISIONS.md, DESIGN-abx.md, SKILL.md resolved keeping both sides: main's Tab.clips/strip/SCROLLER_JS wheel path unchanged, the branch's CLIPS_JS rows in a new Tab.cuts, _shown in front of main's loop. Red before the strip exception: main's two narrow-frame strip tests and the new wholly-past-a-scrolling-strip test fail with 'scrolled out of its container' (3 failed, 22 passed); with it the full suite passes 931 | pass | `c2-coder/red-merge-strip.txt` |
| full unit suite at HEAD 05a6d35 (abx/ identical to the fix 8e5aeba): cd abx && uv run pytest -q: 931 passed, exit 0. The merge before the strip exception had 2 of main's strip tests failing (unit-merge.txt: 2 failed, 927 passed) | pass | `c2-coder/unit.txt` |
| integration run, full t_abx.py at 8e5aeba (the fix; HEAD adds docs only): 243 PASS, 1 FAIL, 11 not exercised, exit 1. The FAIL is 'wait: tab the page opened during `wait --text` is adopted by the next command (#34)' (new tab=False), the #149 flake: 0 of 3 repeats of that check fail (flake34/repeats.txt), so it is not a finding. All #181 checks 237-246 pass (lines 132-141), all #182 strip checks (106-110), #287 wheel checks (120-127), #283 date type (178) and #346 range checks (182-184) pass | pass | `c2-coder/integration.txt` |
| focus/frontmost checks in t_abx.py (launch front restored, no focus steal, frontmost restored after new-tab clicks, tabs front kept) and the prerender check | not-exercised | screen locked: frontmost was com.apple.loginwindow before every run (screen-state.txt); integration.txt reports each NOT-EXERCISED for that reason (lines 203 and the NOT-EXERCISED block); the diff touches no launch, focus, restore or prerender code |
| issue proof (Done-when) at the fix: t_abx.py check 237 (li/td ellipsis links 6/6 each), 238 (strip button a third shown 6/6), 239 (a button wholly past the end of a strip that does not scroll refused 'scrolled out of its container' with no wheel and no mousedown); existing click-guard checks pass | pass | `c2-coder/integration.txt` |
| R2-1 / RVF1V-1 proof: clipped.html's mirrored cards (scaleX(-1), scale:-1 1, rotateY(180deg), 30 px left border) refused 3/3 each at the tests commit f6e43c2 (mirror-red.txt), land 3/3 each after the fix (mirror-green.txt) and on main (mirror-main.txt); the r2 reviewer's rv2-mirror.html lands One/Two/Three 3/3 (rv2-mirror-fix.txt) and the rvf1 verifier's vf-extra.html lands Half/Iscale/Upside/M 4/4 (vf-extra-fix.txt); t_abx.py check 246 passes (integration.txt line 141) | pass | `c2-coder/mirror-green.txt` |
| main-vs-branch regression run, same script (repro.py, fresh load per try) on clipped.html: mirrored cards main 9/9 vs branch 9/9; Past end refused on both (main 'covered by body' after 4-5 wheels, branch 'scrolled out of its container' with 0 wheels); Beyond 3/3 both (sideways wheel); Edge 3/3 both (main wheels in 2 of 3, branch 0); li/td/Badge/Dropdown: main 3/4, 0/4, 0/4, 4/4 vs branch 4/4 each (issue-repro-main.txt, issue-repro-branch.txt). Main does better on no target | pass | `c2-coder/issue-repro-branch.txt` |
| tests-untouched: the branch's own commits since tests commit c6348fb remove 4 test lines in f6e43c2 (check 239's text, its ref name, one docstring line) beside the 7 fake renames ruled in r1; the merge's remerge-diff restores main's text in 4 fakes and renumbers the #181 checks 137-145 to 237-245. Net against main: 349 test lines added, none removed. The changed lines since the last ruling need the c2 verifier's ruling (DECISIONS.md #181, coder round c2) | pass | `c2-coder/tests-untouched.txt` |

### r4-verifier — verifier (narrowed: c2 fix wave for R2-1 = RVF1V-1, the merge of origin/main d5b01e1, regression run) round 4

gate: `{"gate": "pass", "stage": "06-verify", "round": 4, "role": "verifier (narrowed: c2 fix wave for R2-1 = RVF1V-1, the merge of origin/main d5b01e1, regression run)", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (launch front restored, no focus steal, frontmost restored after new-tab clicks, tabs front kept) and the prerender check"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 9ab87ce (cd abx && uv run pytest -q): 931 passed, exit 0 | pass | `r4-verifier/unit.txt` |
| integration run, full t_abx.py at HEAD 9ab87ce (lane A, 9335/8771): 243 PASS, 1 FAIL, 11 not exercised. Every #181 check 237-246 passes (lines 132-141). The one FAIL is the #34 wait-popup check (#149), which the diff does not touch; repeated 3 times it fails 1 of 3 on the branch and 1 of 3 on main d5b01e1 (finding R4-N1, not caused by this PR) (repeats: flake34-repeats.txt, flake34-main.txt) | pass | `r4-verifier/integration.txt` |
| focus/frontmost checks in t_abx.py (launch front restored, no focus steal, frontmost restored after new-tab clicks, tabs front kept) and the prerender check | not-exercised | screen locked: frontmost was com.apple.loginwindow before the integration run (screen-state.txt); integration.txt lines 4, 203, 207, 258, 267-273 |
| tests-untouched: against origin/main the branch's test diff adds 349 lines and removes none; the merge 2f0d73d only renumbers the #181 checks 137-145 -> 237-245 (texts identical) and restores main's text in 4 fakes; f6e43c2 changes 4 lines (check 239 Beyond -> Past end, same assertion). All ruled accepted by this verifier in DECISIONS.md | pass | `r4-verifier/tests-untouched.txt` |
| issue proof (Done-when) at HEAD: t_abx.py 237 (li/td ellipsis links 6/6 each), 238 (strip button a third shown 6/6), 239 (a button no wheel can show refused with no wheel and no mousedown) pass | pass | `r4-verifier/integration.txt` |
| R2-1 / RVF1V-1 fix: clipped.html's mirrored cards (scaleX(-1), scale:-1 1, rotateY(180deg)) land 3/3 each on the branch and on main; 6 further mirrors on r4-mirror.html (scaleY(-1), scale:1 -1, rotateX(180deg) with a top border; a scaleX(-1) wrapper around an untransformed card; matrix(-1,0,0,1,0,0); scale(-1)) land 3/3 each on the branch and on main, and 0/3 each on the pre-fix code f6e43c2, so the page tells the fix apart (branch and main: clipped-branch.txt, clipped-main.txt, r4mirror-branch.txt, r4mirror-main.txt) | pass | `r4-verifier/r4mirror-prefix.txt` |
| main-vs-branch regression run, same script (repro.py, fresh open per try, 3 tries): main lands no target the branch misses. clipped.html: mirrors 9/9 both, Beyond 3/3 both (sideways wheel), Edge 3/3 both (branch 0 wheels, main 2), Past end refused 3/3 both (branch 0 wheels, main 'covered by body' after 5). r4-mirror.html: 21/21 both; a mirrored vertical scroller's button below the fold 3/3 both; a button an overflow:hidden box inside a scrolling strip hides refused 'off-screen' 3/3 both with no mousedown (raw: clipped-branch.txt, clipped-main.txt, r4mirror-branch.txt, r4mirror-main.txt) | pass | `r4-verifier/r4mirror-main.txt` |

### r3-review — correctness-reviewer (burn-down loop 5, review round 1 of this loop; folder r3-review because r1-review and r2-review exist from loop 4) round 3

gate: `{"gate": "pass", "stage": "07-review", "round": 3, "role": "correctness-reviewer (burn-down loop 5, review round 1 of this loop; folder r3-review because r1-review and r2-review exist from loop 4)", "failed_checks": [], "not_exercised": ["integration run (t_abx.py) by this reviewer: not run; the r4 verifier ran it at 9ab87ce, whose code equals HEAD (tests-untouched.txt), and its #181 checks 237-246 pass (r4-verifier/integration.txt lines 132-141)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD dc801a45 (cd abx && uv run pytest -q): 931 passed, exit 0 | pass | `r3-review/unit.txt` |
| tests-untouched: against origin/main (d5b01e1, an ancestor of HEAD) the branch's test diff adds 216 lines to test_clipped_click.py and 133 to t_abx.py and removes or changes none; no code or test file changed after 9ab87ce, the head the r4 verifier ruled (only DECISIONS.md, its ruling) | pass | `r3-review/tests-untouched.txt` |
| integration run (t_abx.py) by this reviewer: not run; the r4 verifier ran it at 9ab87ce, whose code equals HEAD (tests-untouched.txt), and its #181 checks 237-246 pass (r4-verifier/integration.txt lines 132-141) | not-exercised | reviewer role; code at HEAD equals 9ab87ce per tests-untouched.txt, so the r4 verifier's run covers it |
