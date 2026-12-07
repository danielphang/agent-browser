# #180 report: the hidden guard presses what a person sees

**What changed.** Before the guard, `TARGET_JS` (`abx/abx/page.py`) names the node a person presses for the ref, and
that node goes through the unchanged guard (hidden, inert/modal, cover at the click point, off-screen):

- a checkbox or radio that is hidden (size, `visibility`, or opacity with nothing drawn under it), clipped or
  `pointer-events:none` (Tailwind `sr-only`, Bootstrap `btn-check`) is pressed on its first shown `<label>` holding
  no other control, and `click` prints `clicked its label`;
- an element whose own box has no area (a link around a floated image or an absolute span, a `display:contents`
  link, a block link around a float) is pressed on its first descendant box of at least 4x4.

`STYLE_JS` no longer counts a checkbox's or radio's own opacity when a shown element in its parent is drawn under it
(MUI, Ant Design); over nothing it is still hidden, and so goes to its label if it has a shown one. `Tab.box` takes
the first content quad of at least 4x4: Chrome lists an inline label's pieces in order, and the `sr-only` toggle's
label began with its 1x1 hidden input left of the page margin (`r1-coder/quads.txt`). Design note: `design.md`. No
new CDP method.

**Proof it works.** On the new local page `stealth-check/www/checks.html`, main refuses all eight shapes
(`r1-coder/repro-main.txt`). The branch clicks all eight by their own ref. The checkboxes and the radio get a
trusted `change` and read checked, the two label-drawn ones print `clicked its label`, and the four links are
followed. The labelless opacity:0 checkbox over nothing and the `sr-only` checkbox whose only label holds a link are
still refused, with no mousedown (`r1-coder/repro-branch.txt`). `t_abx.py` checks 137-140 assert the same, and every
existing D9 honeypot check stays green (`r1-coder/integration.txt`: 140 PASS, 0 FAIL).

**Decisions made without you** (DECISIONS.md, "The hidden guard presses what a person sees for a ref"):

- A label holding a link, button or field is never pressed, because a press on its text could follow the link.
- The label route also covers clipped and `pointer-events:none` inputs. The Bootstrap radio passes the size rule.
- "Drawn under it" means a shown, overlapping element in the input's parent. It is not a paint check.

**Cost (D9).** A trap laid over a shown box, or with a shown label holding no other control, is no longer refused.
That includes an opacity:0 checkbox over nothing with a shown `<label>`: it is pressed through the label, as a
person who clicks that label ticks it (r1-verifier V1, `rf1-coder/repro-v1v2-branch.txt` "oplabel"). Still refused:
no shown label, or only labels holding another control, and for opacity nothing drawn under it. The node pressed
instead takes the whole guard: a label under an overlay and an empty-box link whose only box is opacity:0 are
refused (r1-verifier V2, `t_abx.py` check 141).

**Unproven / not exercised.** The focus/frontmost checks could not run because the screen was locked
(`r1-coder/screen-state.txt`). The full main-vs-branch `t_abx.py` run is left to the verifier. The shapes are modelled
on the libraries' published CSS and were not checked against those libraries' current source, as the issue also notes.
Pre-existing on main, not this change: #209 (the #164 RV1 key window can catch the previous command's keyup).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py", "main-vs-branch full t_abx.py regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: at the tests commit 54bf6e3 with main's code, the 5 new click-target unit tests fail because the press lands on the ref's own box (5 failed, 656 passed) | pass | `r1-coder/red.txt` |
| test added after the tests commit (inline label whose first quad is its 1x1 hidden input) fails with Tab.box's q[0] and passes with the fix | pass | `r1-coder/red-box.txt` |
| unit suite green at 1cd129b (662 passed) | pass | `r1-coder/unit.txt` |
| tests untouched: since the tests commit 54bf6e3 only 19 added lines in abx/tests/test_click_target.py, 0 removed or changed; vs main 0 removed lines in abx/tests and t_abx.py | pass | `r1-coder/test-diff.txt` |
| issue proof (real Chrome, checks.html, repro.py): main refuses all 8 shapes (hidden; Bootstrap radio covered by label); the branch clicks all 8 by their own ref (checkboxes and radio get a trusted change and read checked, the sr-only and btn-check ones print `clicked its label`, the 4 links are followed), and still refuses the opacity:0 checkbox over nothing and the sr-only checkbox whose only label holds a link, with no mousedown | pass | `r1-coder/repro-branch.txt` |
| main reproduction of the same 10 clicks (for the comparison above) | pass | `r1-coder/repro-main.txt` |
| integration run t_abx.py at 1cd129b, clean tree: 140 PASS, 0 FAIL, 5 not exercised (locked screen); includes the 4 new #180 checks (137-140: see-through checkboxes, label route, empty-box links, the two traps still refused) and every existing D9 honeypot check (opacity-0 link, off-screen input, covered button, covered and opacity-0 StaticText, backdrop footer link) and probe: no untrusted input | pass | `r1-coder/integration.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | Screen locked during the run: screen-state.txt shows com.apple.loginwindow frontmost; t_abx.py prints them NOT-EXERCISED. |
| main-vs-branch full t_abx.py regression run | not-exercised | The verifier's check: one lane-A run per agent; the coder ran the branch only. The issue's own page was compared main vs branch (repro-main.txt, repro-branch.txt). |
