# #181: the click point comes from the part of the element its containers show

## What changed
`Tab.click_node` (abx/abx/page.py) used to draw its point from the element's whole, unclipped box. A link cut by an
ellipsis in its `<li>` or `<td>`, or a button a third shown at the end of a horizontal strip, was then pressed on its
hidden part most of the time and refused as `covered by body`. `CLIPS_JS` replaces `SCROLLER_JS`: it lists every
ancestor on the element's containing-block chain that clips it, as its padding box less scrollbars, with whether it
scrolls vertically. An absolute box skips static ancestors, and a fixed box escapes them all. Ancestors with no client
area are skipped. An axis whose overflow stays `visible` (beside `clip` on the other) spans -1e9..1e9, so it cuts
nothing. `_shown` cuts the box's width by every clip, and its height only by the clips inside the innermost vertical
scroller or frame viewport; the point is drawn from what is left. If nothing is left, the click is refused
`not clickable (scrolled out of its container)` before any pointer input. Vertical scrollers, the boxes around them,
frames and the page keep main's random point and wheel. The #174 cover path wheels over the innermost clip that
scrolls, as `clips[0]` did on main. No new CDP method and no new tell. Docs: SKILL.md, DESIGN-abx.md, TELLS.md D9,
DECISIONS.md.

Fix wave rf1 (r1 verifier F1-F3, all `blocking` under Severity (a)): r1 also cut the height by boxes around a scroller
or a frame, and by an `overflow-x:clip` header, so a link below the fold of a list in an `overflow:hidden` app shell
(F1), a button below the fold of an iframe in an `overflow:hidden` card (F2) and an absolute dropdown below an
`overflow-x:clip` header (F3) were refused where main clicks them. The rows behind each refusal are in
`rf1-coder/instrument-before.txt`. The wave's commits are d886380 (tests), 86ee4c8 (fix) and a1d21bc (docs).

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

## Unproven / not-exercised
- The 5 focus/frontmost checks: the screen was locked in every run (`r1-coder/screen-state.txt`,
  `rf1-coder/screen-state.txt`). The diff touches no launch or focus code.
- Test lines changed after the tests commit c6348fb: 7 lines in 4 existing fakes (`page.SCROLLER_JS` renamed to
  `page.CLIPS_JS`, FakeScroller's rect turned into a row), ruled accepted by the r1 verifier in DECISIONS.md #181. The
  rf1 wave adds test lines only (`rf1-coder/tests-untouched.txt`).
- Not modelled (nit C1): transformed, filtered or `contain` ancestors as containing blocks, and `clip-path`. Such
  boxes keep main's unclipped point.
- The card's frame page carries no probe.js: a probe inside an iframe counts the first mousedown of a click into the
  frame as unfocused (B5), on main as on the branch (`rf1-coder/frame-focus-main-vs-branch.txt`). The first rf1 run
  with the probe there failed B5 for that reason alone (`rf1-coder/integration-147a09e.txt` line 146). Check 144 reads
  the frame's own text instead.

## Pre-existing
#209: the #164 V1 check's key window catches the previous command's keyup. It failed once at faa1fad
(`r1-coder/integration-faa1fad.txt` line 36) and passed at ee0f292. It failed once more in rf1
(`rf1-coder/integration-run1.txt` line 36), and the rerun at the same code passed (`rf1-coder/integration.txt`).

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
