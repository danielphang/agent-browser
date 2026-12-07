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

**Fix wave rf1** (r1-verifier V1, V2). V1: the cost below now names the label route for an opacity:0 checkbox.
V2: a mutant that presses the node `TARGET_JS` names with no guard (`rf1-coder/mutant.diff`) passed all 662 unit
tests and `t_abx.py` checks 137-140. `checks.html` now also holds a `sr-only` checkbox whose label is under an
overlay and a `display:contents` link whose only box is opacity:0, and `t_abx.py` check 141 asserts both are
refused with nothing pressed. On the mutant it fails: the covered label's press hit the overlay while abx printed
`ok` / `clicked its label` (`rf1-coder/mutant-integration.txt`). On the branch it passes (`rf1-coder/integration.txt`).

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
Pre-existing on main, not this change: #209 (the #164 key window can catch the previous command's keyup). It
failed one #164 type check (V1 or RV1) in each rf1 run, with abx/ unchanged since r1 (`rf1-coder/flake-209.txt`).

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

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py", "full t_abx.py on main for comparison"], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at ca23b67 (662 passed, exit 0) | pass | `r1-verifier/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges 54bf6e3..HEAD over abx/tests and t_abx.py has 0 removed or changed lines (only added lines; no merge commits); vs origin/main 124+49 added, 0 removed. No DECISIONS.md ruling needed | pass | `r1-verifier/test-diff.txt` |
| integration t_abx.py on the branch at ca23b67, clean tree: 140 PASS, 0 FAIL, exit 0; #180 checks 137-140 and every existing D9 honeypot check and probe: no untrusted input pass | pass | `r1-verifier/integration.txt` |
| issue Done-when (real Chrome, checks.html, verifier's own repro.py): the three checkbox shapes, the clipped radio and the four empty-box links are each clicked by their own ref with a trusted change or the link followed; the opacity:0 checkbox over nothing (no label) and the sr-only checkbox whose label holds a link are refused with no mousedown; t_abx 'honeypot: opacity-0 link refused' and 'off-screen input refused' stay green | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch regression run of the same 20-target reproduction (checks.html + verify180.html): main refuses 18/20 and presses the 2 plain controls; the branch presses every control main presses, the same way (no `clicked its label`), and no target main handles better | pass | `r1-verifier/repro-main.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | Screen locked: screen-state.txt shows com.apple.loginwindow frontmost before both browser runs; t_abx.py printed 5 NOT-EXERCISED focus lines (integration.txt). |
| full t_abx.py on main for comparison | not-exercised | Not run by decision: the branch run has 0 FAIL, so main cannot do better on any shared check; the decision-relevant main-vs-branch comparison is repro-main.txt vs repro-branch.txt. |

Findings:
- **V1** (should-fix) The recorded D9 cost understates what is now pressed. DECISIONS lists the label route for a checkbox 'hidden by size, visibility, clipping or pointer-events:none' and says one 'over nothing ... still is' refused; the PR says 'A trap over nothing ... is still refused'. TARGET_JS routes ANY checkbox STYLE_JS calls hidden, opacity:0 included, so an opacity:0 checkbox over nothing with a shown <label for> is pressed through its label (verify180.html V3: `ok / clicked its label`, trusted change). Behaviour is defensible (a person clicking that label toggles it too; it is the common custom-checkbox pattern), but the tradeoff the user reviews must say so. — repro-branch.txt 'RESULT click oplabel' (mousedowns=['oplabellbl'], changes input/change trusted, value checked); repro-main.txt same target refused hidden
- **V2** (should-fix) The change's safety claim is that the redirected node 'takes the whole guard'. No test exercises a redirected node that fails the guard: the unit fake makes every guard pass, and t_abx check 140's two traps are refused because TARGET_JS returns null, before any redirect. A later change that skipped the guard on the label or the empty-box content would pass every test. The verifier showed the guard does hold today: a sr-only checkbox whose label is covered by an overlay is refused 'covered by div' (V8), and a display:contents link whose only box is opacity:0 is refused 'hidden' (V7), nothing pressed. — repro-branch.txt 'RESULT click cov' and 'RESULT click lnkhp' (exit 1, mousedowns=[]); verify180.html V7, V8

### rf1-coder — coder (fix wave rf1 after r1-verifier) round 2

gate: `{"gate": "fail", "stage": "06-code", "round": 2, "role": "coder (fix wave rf1 after r1-verifier)", "failed_checks": ["integration whole run at 73f2f4f: 140 PASS, 1 FAIL in each of two runs. The FAIL is t_abx.py's #164 type key window (run 2: V1, run 1: RV1), open issue #209 on main: its key list begins with the previous command's keyup ('u','e',...). abx/ is identical to r1, where both full runs passed, and the #164 checks run before check_hidden_guard, the only code this round touched (flake-209.txt; run 1: integration-run1.txt)"], "not_exercised": ["focus/frontmost checks in t_abx.py", "main-vs-branch full t_abx.py regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 73f2f4f (abx/ identical to r1's ded1d44): 662 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges 54bf6e3..HEAD over abx/tests and t_abx.py has 27 added lines, 0 removed or changed, no merge commits; this round adds 8 lines to t_abx.py (ALL_CHECKS[141] and its check). No ruling needed | pass | `rf1-coder/test-diff.txt` |
| issue Done-when, t_abx.py at 73f2f4f, clean tree, both runs: #180 checks 137-140 (the three checkbox shapes and the clipped radio clicked by their own ref with a trusted change, the four empty-box links followed, the labelless opacity:0 checkbox and the sr-only checkbox whose label holds a link refused with nothing pressed) plus 'honeypot: opacity-0 link refused' and 'honeypot: off-screen input refused' pass | pass | `rf1-coder/integration.txt` |
| integration, #180 and D9 checks, both runs at 73f2f4f: new check 141 (a sr-only checkbox whose label is under an overlay refused 'covered by div', a display:contents link whose only box is opacity:0 refused 'hidden', no mousedown, no change) and every D9 honeypot check and 'probe: no untrusted input' pass | pass | `rf1-coder/integration.txt` |
| integration whole run at 73f2f4f: 140 PASS, 1 FAIL in each of two runs. The FAIL is t_abx.py's #164 type key window (run 2: V1, run 1: RV1), open issue #209 on main: its key list begins with the previous command's keyup ('u','e',...). abx/ is identical to r1, where both full runs passed, and the #164 checks run before check_hidden_guard, the only code this round touched (flake-209.txt; run 1: integration-run1.txt) | fail | `rf1-coder/integration.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | Screen locked: screen-state.txt shows com.apple.loginwindow frontmost before every browser run; t_abx.py printed 5 NOT-EXERCISED focus lines (integration.txt). |
| main-vs-branch full t_abx.py regression run | not-exercised | The verifier's check: one lane-A agent at a time; this round ran the branch (twice) and a mutant only. |
