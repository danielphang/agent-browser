# #181: the click point comes from the part of the element its containers show

## What changed
`Tab.click_node` (abx/abx/page.py) used to draw its point from the element's whole, unclipped box. A link cut by an
ellipsis in its `<li>` or `<td>`, or a button a third shown at the end of a horizontal strip, was then pressed on its
hidden part most of the time and refused as `covered by body`. `CLIPS_JS` replaces `SCROLLER_JS`: it lists every
ancestor on the element's containing-block chain whose `overflow` is not `visible`, as its padding box less
scrollbars, with whether it scrolls vertically. An absolute box skips static ancestors, and a fixed box escapes them
all. Ancestors with no client area are skipped. `_shown` cuts the box on the axes no wheel can change (each clip's
width, and the height of clips that do not scroll vertically), and the point is drawn from what is left. If nothing is
left, the click is refused `not clickable (scrolled out of its container)` before any pointer input. Vertical
scrollers, frames and the page keep main's random point and wheel. The #174 cover path wheels over the innermost clip
that scrolls, as `clips[0]` did on main. No new CDP method and no new tell. Docs: SKILL.md, DESIGN-abx.md, TELLS.md D9,
DECISIONS.md.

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

## Unproven / not-exercised
- The 5 focus/frontmost checks: the screen was locked (`r1-coder/screen-state.txt`). The diff touches no launch or
  focus code.
- Test lines changed after the tests commit c6348fb are 7 lines in 4 existing fakes: `page.SCROLLER_JS` renamed to
  `page.CLIPS_JS`, and FakeScroller's rect turned into a row. They await the r1 verifier's ruling
  (`r1-coder/tests-untouched.txt`, DECISIONS.md #181).
- Not modelled (nit C1): transformed, filtered or `contain` ancestors as containing blocks, and `clip-path`. Such
  boxes keep main's unclipped point.

## Pre-existing
#209: the #164 V1 check's key window catches the previous command's keyup. It failed once at faa1fad
(`r1-coder/integration-faa1fad.txt` line 36) and passed at ee0f292.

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
