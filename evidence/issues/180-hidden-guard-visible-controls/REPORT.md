# #180 report: the hidden guard presses what a person sees

**Status at c2-coder (558fe76 and its evidence commit).** Not merged yet. This round merged `origin/main` (`ee5afb3`)
and fixed the reviewer's open should-fix C1. The merge also exposed a disabled toggle pressed through its label, which
this round fixed too. A verifier round still has to rule the test lines the merge changed (`DECISIONS.md`, "The
hidden guard after the merge with main"), and a reviewer has to read the final diff. Gates: `r3-gatekeeper/gates.txt`
and `c2-coder/verdict.json`.

**What changed.** Before the guard, `TARGET_JS` (`abx/abx/page.py`) names the node a person presses for the ref, and
that node goes through the unchanged guard (hidden, inert/modal, cover at the click point, off-screen):

- a checkbox or radio that is hidden (size, `visibility`, or opacity with nothing drawn under it), clipped or
  `pointer-events:none` (Tailwind `sr-only`, Bootstrap `btn-check`) is pressed on its first shown `<label>` holding
  no other control, and `click` prints `clicked its label`;
- an element whose own box has no area (a link around a floated image or an absolute span, a `display:contents`
  link, a block link around a float) is pressed on its first descendant box of at least 4x4;
- a disabled control names no other node, so the guard judges the control itself and refuses it before any input, as
  main does (#277).

A label may hold a hidden `<input>`, as Rails' `check_box` helper writes it; that input counts as no control.

`STYLE_JS` no longer counts a checkbox's or radio's own opacity when a shown element in its parent overlaps it by at
least 4x4 (MUI, Ant Design). Over nothing it is still hidden, so it goes to its label if it has a shown one. `Tab.box`
takes the first content quad of at least 4x4. Chrome lists an inline label's pieces in order, and the `sr-only`
toggle's label began with its 1x1 hidden input left of the page margin (`r1-coder/quads.txt`). Design note:
`design.md`. No new CDP method: the code uses `Runtime.callFunctionOn` and `DOM.describeNode`, both allowlisted.

**Proof it works.** On the new local page `stealth-check/www/checks.html`, main refuses all eight shapes
(`r1-coder/repro-main.txt`). The branch clicks all eight by their own ref. The checkboxes and the radio get a
trusted `change` and read checked, the two label-drawn ones print `clicked its label`, and the four links are
followed. Still refused with no mousedown: the labelless opacity:0 checkbox over nothing, the same beside shown text it
does not overlap (`#hpbeside`), the `sr-only` checkbox whose only label holds a link, a `sr-only` checkbox whose label
is under an overlay, a `display:contents` link whose only box is opacity:0, and a disabled `sr-only` toggle. The
`sr-only` toggle whose label also holds Rails' hidden input is clicked through its label. The full run at 558fe76
(after the merge with main) has `t_abx.py` checks 233-239 PASS, `honeypot: opacity-0 link refused` and `off-screen
input refused` PASS, and main's disabled-control checks PASS (`c2-coder/integration.txt`). That run's two FAILs, the #164 V1 key window (#209) and the #287 grid far click (#340), passed 3 of 3 repeats of the same command, so both are flakes (`c2-coder/flakes.txt`). Main vs
branch: `r2-verifier/main-vs-branch.txt` and `r1-verifier/repro-main.txt` show no target main handles better. For the
two toggles this round added, main refuses both (`c2-coder/repro-main.txt`).

**Fix waves.** rf1 (r1-verifier V1, V2): the recorded D9 cost names the label route for an opacity:0 checkbox, and
check 141 (237 since the merge) proves the node pressed instead takes the whole guard. A mutant that skips the guard
fails it (`rf1-coder/mutant-integration.txt`). rvf1 (r1-review R1): `#hpbeside` pins the overlap rule. A mutant that
drops the overlap test presses it and fails check 140 (236 since the merge; `rvf1-verifier/mutant-integration.txt`).

c2 (merge with main, r2-review C1): `origin/main` merged with four conflicts, each resolved keeping both sides. The
branch's five `t_abx.py` checks moved from positions 137-141 to 233-237, behind main's new checks. On the merged tree a
disabled `sr-only` toggle printed `ok` and `clicked its label`, the page logged a mousedown on the label, and nothing
was ticked (`c2-coder/repro-merged-before.txt`). Main refuses it as `hidden` (`c2-coder/repro-main.txt`). `TARGET_JS`
now gives null for a `:disabled` node, and its label filter skips `<input type=hidden>`. On the same page the branch
then clicks the Rails toggle through its label and refuses the disabled one with no mousedown
(`c2-coder/repro-branch.txt`). `t_abx.py` checks 238 and 239 cover both (added lines only). The reviewer's nit C2 (the
`clicked its label` flag relies on `press()` returning None) is not changed.

**Decisions made without you** (DECISIONS.md, "The hidden guard presses what a person sees for a ref" and "The hidden
guard after the merge with main"):

- A label holding a link, button or field is never pressed, because a press on its text could follow the link.
- The label route also covers clipped and `pointer-events:none` inputs. The Bootstrap radio passes the size rule.
- "Drawn under it" means a shown element in the input's parent that overlaps it by 4x4. It is not a paint check.
- A disabled `sr-only` toggle is refused as `hidden`, the message main gives. Running the disabled check before the
  redirect would say `disabled`, but it reorders main's guard for every element, so it was not taken.

**Cost (D9).** A trap laid over a shown box, or with a shown label holding no other control, is no longer refused.
That includes an opacity:0 checkbox over nothing with a shown `<label>`: it is pressed through the label, as a
person who clicks that label ticks it (`rf1-coder/repro-v1v2-branch.txt` "oplabel").

**Unproven / not exercised.** The focus/frontmost checks never ran: the screen was locked for every integration run
(`*/screen-state.txt`: `com.apple.loginwindow`). The diff does not touch launch or focus code. The shapes are
modelled on the libraries' published CSS, not checked against their current source. Pre-existing on main: #209 (the
#164 key window catches the previous keyup, `rf1-coder/flake-209.txt`), #149 (wait-popup timing) and #340 (a far click on a grid page ends `off-screen` under load, `c2-coder/flakes.txt`).

**Deferred / filed.** #257: a checkbox moved off-screen (`left:-9999px`) and drawn by its label is still refused
`off-screen` (found in `r1-review`, out of scope per `INTENT.md`).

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

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at bb1ae08: 662 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges 54bf6e3..HEAD over abx/tests and t_abx.py has 27 added lines, 0 removed or changed, no merge commits (fix wave 73f2f4f adds 8 t_abx.py lines: ALL_CHECKS[141] and its check). No DECISIONS.md ruling needed | pass | `r2-verifier/test-diff.txt` |
| integration t_abx.py on the branch at bb1ae08, clean tree, 2 runs. Run 2: 141 PASS, 0 FAIL, exit 0 (#180 checks 137-141, every D9 honeypot check, probe: no untrusted input). Run 1: 140 PASS, 1 FAIL, the only FAIL being #209's key-window check 113 (previous command's keyup 251 ms before t0, inside the 300 ms pad; integration-run1.txt, gap209.txt). A main-vs-branch A/B of the same type command shows the branch does not shorten that gap (gapbench.txt), so run 1's FAIL is #209, not this change | pass | `r2-verifier/integration.txt` |
| issue Done-when, real Chrome on checks.html at bb1ae08 (verifier's repro.py): the three checkbox shapes and the clipped radio clicked by their own ref with a trusted change, the four empty-box links followed, the opacity:0 checkbox over nothing and the sr-only checkbox whose label holds a link refused with no mousedown; plus rf1's two fixtures (label under an overlay: covered by div; display:contents link whose only box is opacity:0: hidden) refused with no mousedown; t_abx 'honeypot: opacity-0 link refused' and 'off-screen input refused' pass | pass | `r2-verifier/repro-branch.txt` |
| main-vs-branch regression, same 22-target reproduction (checks.html + verify180.html): main 53960da refuses 20 and presses the 2 plain controls; the branch presses those 2 the same way and does worse on no target. Full t_abx.py: main 136 PASS / 0 FAIL with its own t_abx.py; every check main passes also passes in branch run 2 (main-vs-branch.txt) | pass | `r2-verifier/repro-main.txt` |
| #209 key window, main vs branch A/B: 10 interleaved rounds of `abx type <Late icon> late` on one throwaway Chrome; abx exit minus the last keyup the page logged: main median 299 ms (242-323, n=9; round 9's log was not flushed before shutdown), branch median 299 ms (201-554, n=10). Load average 6-7 during the run. The branch does not end type sooner | pass | `r2-verifier/gapbench.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | Screen locked: screen-state.txt shows com.apple.loginwindow frontmost before every browser run; t_abx.py printed 5 NOT-EXERCISED focus lines in each run (integration.txt, integration-run1.txt, integration-main.txt). |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 933e96c: 662 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges 54bf6e3..HEAD over abx/tests and t_abx.py: 27 added, 0 removed or changed lines, no merge commits; vs origin/main 0 removed test lines. No ruling needed | pass | `r1-review/test-diff.txt` |

Findings:
- **R1** (should-fix) The overlap condition is the only thing that tells an MUI/Ant checkbox (opacity:0 over a box it draws) from an opacity:0 trap checkbox that sits beside shown text, and no test asserts it. The only negative fixture, #hpcheck, has a parent (div.hp) with no other element, so `[...el.parentNode.querySelectorAll('*')].some(under)` is false whatever `under` checks. A change that drops or loosens the >=4x4 overlap (for example any shown element in the parent counts) would still pass all 662 unit tests and t_abx checks 137-141. That would quietly widen the D9 cost DECISIONS.md records, from an input 'laid over' a shown box to an input that merely has a shown sibling, which is a common honeypot shape. — overlap-fixtures.txt (every opacity:0 fixture on the local pages; checks.html:60 is the only negative and its parent holds nothing else; r2-verifier/verify180.html optrap tests only the overlapping, pressed side)

### rvf1-coder — coder (review fix wave rvf1 after r1-review) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (review fix wave rvf1 after r1-review)", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (abx/ unchanged since 416980e; tree equal to 5956b9e): 662 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges 54bf6e3..HEAD over abx/tests and t_abx.py has 28 added lines, 0 removed or changed, no merge commits; this round adds 1 line (the hpbeside entry in check 140's refused set). No ruling needed | pass | `rvf1-coder/test-diff.txt` |
| issue Done-when at 5956b9e: #180 checks 137-141 pass (check 140 now also refuses #hpbeside: exit 1, 'error: not clickable (hidden)', no mousedown, no change, unchecked), plus 'honeypot: opacity-0 link refused' and 'honeypot: off-screen input refused' | pass | `rvf1-coder/integration.txt` |
| integration t_abx.py at 5956b9e: 141 PASS, 0 FAIL, exit 0. An earlier run on the same tree before commit (integration-run1.txt) had 140 PASS, 1 FAIL: #34 'tab the page opened during wait --text is adopted' (wait 5.6 s, no ?popup=1 tab), the known timing flake open on main as #149; it passed in the mutant run and in this rerun (wait 4.7 s) | pass | `rvf1-coder/integration.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | Screen locked: screen-state.txt shows com.apple.loginwindow frontmost before every run; t_abx.py printed 5 NOT-EXERCISED focus lines (integration.txt:4,150,155-157). |
| main-vs-branch regression run | not-exercised | The verifier's check; this round changed only a test fixture and one t_abx.py line, no abx/ code (test-diff.txt numstat). |

### rvf1-verifier — verifier (re-check after review fix wave rvf1) round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier (re-check after review fix wave rvf1)", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at d28edfa: 662 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests untouched: first-parent non-merge diff 54bf6e3..HEAD over abx/tests and t_abx.py has 0 removed or changed lines and no merge commits; the fix wave (416980e..HEAD) adds 1 t_abx.py line and 1 checks.html line, nothing else outside evidence/. No ruling needed | pass | `rvf1-verifier/test-diff.txt` |
| R1 fixed and the issue's proof at d28edfa: checks 137-141 PASS. Check 140 refuses #hpbeside (exit 1, 'error: not clickable (hidden)', downs [], changes [], unchecked) alongside #hpcheck and #terms. 'honeypot: opacity-0 link refused' and 'off-screen input refused' PASS (integration.txt:21-22) | pass | `rvf1-verifier/integration.txt` |
| integration t_abx.py at d28edfa: 141 PASS, 0 FAIL, 5 not exercised (lock), exit 0 | pass | `rvf1-verifier/integration.txt` |
| R1 fixture pins the overlap rule: with mutant.diff (the two >=4 overlap lines dropped from STYLE_JS under) applied to a git-archive scratch copy of HEAD, check 140 FAILs only because abx pressed #hpbeside (exit 0, downs ['hpbeside'], trusted change, checked) (mutant-integration.txt:115). The run's only other FAIL is #34 wait-popup (mutant-integration.txt:141), the timing flake open on main as #149. It passed at the real HEAD in integration.txt | pass | `rvf1-verifier/mutant-integration.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | Screen locked: screen-state.txt shows com.apple.loginwindow frontmost; t_abx.py printed 5 NOT-EXERCISED lock lines (integration.txt:4,150,155-157). |
| main-vs-branch regression run | not-exercised | No abx/ code changed in this fix wave (test-diff.txt: only one t_abx.py line and one checks.html fixture line). The r2-verifier ran main-vs-branch on the same abx/ code. |

### r2-review — correctness-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 2, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 22913c6: 662 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges 54bf6e3..HEAD over abx/tests and stealth-check/t_abx.py has 28 added lines, 0 removed or changed, 0 merge commits. No ruling needed | pass | `r2-review/test-diff.txt` |

Findings:
- **C1** (should-fix) The label filter rejects any label holding an `input` other than the checkbox, and the selector `input` also matches `<input type=hidden>`. Rails' check_box helper writes a hidden input (the unchecked value) right before the checkbox, so the canonical Tailwind sr-only toggle written in a Rails label block (`<label><input type=hidden name=x value=0><input type=checkbox class=sr-only>...</label>`) gets no label and stays `not clickable (hidden)`. That is the exact Tailwind shape #180 targets. Not a regression: main refuses the sr-only toggle too (r1-coder/repro-main.txt 'RESULT dark'). DECISIONS.md's own rule is 'a label holding a link, a button or a field is never pressed', and a hidden input is not a field a person can press. — repro-branch.txt: on rails-toggle.html, `abx click e4` on 'Email alerts' (label holds a hidden input) gives exit 1 'error: not clickable (hidden)' and the snapshot stays unchecked; the identical toggle without the hidden input, 'Push alerts' (e7), gives 'ok / clicked its label', title 'changed push trusted=true', snapshot '(checked, focused)'.

### r3-gatekeeper — gatekeeper round 3

gate: `{"gate": "pass-with-fixes", "stage": "09-gate", "round": 3, "role": "gatekeeper", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gate.py on every earlier verdict: none invalid; last verifier (rvf1-verifier) pass, last reviewer (r2-review) pass-with-fixes, no open blocking and no failed check in either | pass | `r3-gatekeeper/gates.txt` |
| test-change rule at f4019c3: first-parent non-merge diff 54bf6e3..HEAD over abx/tests and t_abx.py has 28 added lines, 0 removed or changed, no merge commits. Nothing to rule | pass | `r3-gatekeeper/test-diff.txt` |
| spot-check: r2-review C1 reproduction and rvf1-verifier's 141 PASS / 0 FAIL integration run say what the verdicts claim | pass | `r3-gatekeeper/spot-check.txt` |

Findings:
- **C1** (should-fix) The label filter's `input` matches <input type=hidden>, so a Rails-written Tailwind sr-only toggle (hidden input inside the label) gets no label and stays `not clickable (hidden)`. Not a regression. The loop cap is not reached, so under the merge rule it goes to a fix wave before merge. — ../r2-review/repro-branch.txt lines 18-20 (e4 refused) vs 42-46 (e7 clicked its label)

### c2-coder — coder (c2, burn-down loop 5 carry-over: merge origin/main, fix wave on r2-review C1) round 4

gate: `{"gate": "pass", "stage": "issue-180-code", "round": 4, "role": "coder (c2, burn-down loop 5 carry-over: merge origin/main, fix wave on r2-review C1)", "failed_checks": [], "not_exercised": ["test lines changed in the conflict resolution (git show --remerge-diff 171aef0): t_abx.py check_hidden_guard's ALL_CHECKS[137]-[141] -> [233]-[237] (4 lines), its call's comment label 10i -> 10s (1 line); the five #180 names moved to the end of ALL_CHECKS unchanged. Listed in DECISIONS.md 'The hidden guard after the merge with main'; the coder may not rule them", "focus/frontmost checks of t_abx.py (11 lock-forced NOT-EXERCISED lines)", "main-vs-branch full t_abx.py regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 558fe76 (merge 171aef0 + tests 6d1b902 + fix): 911 passed, exit 0 | pass | `c2-coder/unit.txt` |
| issue Done-when and C1 at 558fe76: t_abx.py checks 233-239 PASS (integration.txt:132-138). 238: the sr-only toggle whose label also holds Rails' hidden input prints `ok` / `clicked its label`, mousedown on emaillbl, trusted change, checked. 239: the disabled sr-only toggle exits 1 `not clickable (hidden)`, no mousedown, no change. `honeypot: opacity-0 link refused` and `off-screen input refused` PASS (integration.txt:21-22); main's #277 disabled click and hover checks PASS (integration.txt:114-115) | pass | `c2-coder/integration.txt` |
| integration t_abx.py at 558fe76 on 9335/8771: first run 235 PASS, 2 FAIL, 11 not exercised, exit 1; the same command 3 more times: 237 PASS, 0 FAIL, 11 not exercised, exit 0 each. The two FAILs passed 3 of 3 repeats, so both are flakes (commented on #340): #164 V1 caught the previous command's keyup ('u','e','latefield'), #209 on main; #287 V287-3 grid90.html ended one of three loads `off-screen` with the page at 2043, the #340 shape. The diff changes TARGET_JS, which returns null for the Export button and the type targets, since both have area (inferred from the code, not instrumented) | pass | `c2-coder/flakes.txt` |
| tests-untouched diff, the branch's own commits since tests commit 54bf6e3 (first-parent, no merges): 38 added lines, 0 removed or changed (this round: 6d1b902 adds 11 t_abx.py lines, checks 238 and 239) | pass | `c2-coder/tests-diff.txt` |
| test lines changed in the conflict resolution (git show --remerge-diff 171aef0): t_abx.py check_hidden_guard's ALL_CHECKS[137]-[141] -> [233]-[237] (4 lines), its call's comment label 10i -> 10s (1 line); the five #180 names moved to the end of ALL_CHECKS unchanged. Listed in DECISIONS.md 'The hidden guard after the merge with main'; the coder may not rule them | not-exercised | The coder may not rule test-line changes (SKILL.md Gates, test-change rule); the next verifier rules them. Raw diff: tests-diff.txt section 2. |
| focus/frontmost checks of t_abx.py (11 lock-forced NOT-EXERCISED lines) | not-exercised | Screen locked: screen-state.txt shows com.apple.loginwindow frontmost before every run; integration.txt prints 11 NOT-EXERCISED lines. |
| main-vs-branch full t_abx.py regression run | not-exercised | One lane-A integration run at a time; this round spent its runs on the branch and the flake repeats. The changed shapes were run on main and the branch with the same script: repro-main.txt (main refuses all three toggles), repro-branch.txt. |
