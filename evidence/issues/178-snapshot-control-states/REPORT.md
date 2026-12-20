# Issue #178 — default snapshot: control states and visible text inside labelled controls

**Status: verified and reviewed. Last verifier (r2) gate `pass`, last reviewer (r1-review) gate `pass`, no blocking
or should-fix finding open, no failed check. Gatekeeper gates for every round: `gatekeeper/gates.txt`.**

## What changed
- `abx/abx/page.py` `INTERACTIVE` gains `gridcell`, `menuitemcheckbox`, `menuitemradio`, `treeitem` and
  `DisclosureTriangle` (Chrome's role for `<summary>`). The default snapshot now prints
  `- gridcell "8" (disabled) [eN]`, `- menuitemcheckbox "Show carts" (checked) [eN]`,
  `- DisclosureTriangle "Price" (expanded) [eN]` and so on, where main printed a bare `- StaticText "8" [eN]`.
- `walk` passes down the nearest kept control instead of an `in_control` flag. `_repeats` leaves out a StaticText under
  that control when the control has an AX value, when its name already says the text, or when the text has no letter
  or digit. A link named "View details" by `aria-label` now keeps its visible `$45 · 2:30 PM · 4 spots` under it.
- Fix wave rf1 (verifier V1): text under a valued control is always left out, so a date or time part's drawn
  `01`/`January`/`mm` no longer prints under its `= "1"` line. New local pages `stealth-check/www/roles.html` and
  `dates.html`, real Chrome 158 captures `abx/tests/ax_roles.json` and `ax_dates.json`, new unit tests and t_abx.py
  checks 134-136.
- Docs: `skills/browser/SKILL.md`, `DESIGN-abx.md`, `abx/tests/CONTRACT.md`, `DECISIONS.md`.

## Proof it works (Done-when, at the final code 126e065; later commits are evidence only)
- Live, through the real CLI on a throwaway Chrome: roles.html lists gridcell 8 `(disabled)` and 9 `(selected)`,
  menuitemcheckbox Show carts `(checked)`, menuitemradio Sort by time `(checked)`, treeitem Lessons `(expanded)`,
  DisclosureTriangle Price `(expanded)`, collapsed ones on their own lines, both "View details" links' visible text
  under them, `--find 2:30` finds the link (main: nothing matches), and after `abx click` on More filters it shows
  `(expanded, focused)`. Main prints bare StaticText for all of these: `r2-verifier/live/diff.txt`.
- Unit level: the new tests fail on main's page.py (`r1-coder/red.txt`, `rf1-coder/red.txt`) and pass on the branch;
  654 passed (`r2-verifier/unit.txt`). The existing not-duplicated test runs unchanged.
- Re-render at the reviewed head: `r1-review/render-head.txt`.
- Merge rule (3): `origin/main` ae01769 is already in the branch (`git merge origin/main`: already up to date); full
  unit suite on macOS at the gatekeeper head: 654 passed (`gatekeeper/rebased-tests.txt`).
- No regression: every local page except roles.html snapshots identically with main and the branch, through the CLI
  (`r2-verifier/live/diff.txt`) and in the render of all 30 pages (`r2-verifier/render-diff-main-ae01769-vs-head-pages.txt`).
  Integration at 126e065: 134 PASS, 2 FAIL, 5 not exercised; the 2 FAILs are open flakes #209 and #149, the same two
  checks main ae01769 fails (`r2-verifier/integration.txt`, `r2-verifier/main-vs-branch-integration.txt`).
- No new automation tell: no CDP call, allowlist, TELLS.md or probe change (`r2-verifier/no-new-tell.txt`).
- Tests untouched: no test assertion removed or changed since the tests commit 800ea71; the one changed line, the
  CONTRACT.md `format_snapshot` prose row, is ruled accepted in DECISIONS.md by the r1 and r2 verifiers
  (`r2-verifier/tests-diff.txt`). The gatekeeper found no unruled test change.

## Unproven / not exercised
- Focus and frontmost checks (5 in t_abx.py): the screen was locked during every integration run
  (`r2-verifier/screen-state.txt`). The diff touches no launch or focus code.
- Role names come from Chrome 158. Another Chrome version could name `<summary>` differently.

## Deferred
- A closed treeitem or `aria-expanded=false` button prints like one that cannot open (verifier V2, rf1-coder C2):
  #250.
- Open nits V3 (empty gridcell lines), V4 (icon-ligature text), R2/R2-N1 (SKILL.md text sentence), R1 (`_name`
  helper name): #251.

## Decisions made without you
- The text rule checks the control's name and value and drops text with no letter or digit; the issue proposed the
  name alone, which printed 12 field values twice on fields.html and a `×` line under every `aria-label="Close"`
  button (`r1-coder/render-diff-issue-rule.txt`).
- Collapsed or unticked items still show no state, as #105 decided; SKILL.md says a closed tree item shows none. The
  wider gap is #250.
- Matching is case-sensitive, as the issue proposed.
- Gatekeeper: the three agents' proposals for the collapsed-state gap were filed once (#250); the open nits were
  filed as one follow-up (#251) rather than another fix wave, since none is blocking or should-fix.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (5)", "main-vs-branch integration regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: at the tests commit 800ea71 with main's page.py, the 4 new behaviour tests fail for the missing role lines / dropped text (4 failed, 649 passed) | pass | `r1-coder/red.txt` |
| unit suite green on the branch (653 passed) | pass | `r1-coder/unit.txt` |
| tests untouched after the tests commit (git diff 800ea71 -- abx/tests stealth-check/t_abx.py is empty) | pass | `r1-coder/tests-diff.txt` |
| issue proof (unit level): format_snapshot on the real Chrome 158 capture of roles.html prints gridcell (disabled)/(selected), menuitemcheckbox and menuitemradio (checked), treeitem and DisclosureTriangle (expanded) and collapsed ones on their own lines, and each aria-labelled link's visible text under it | pass | `r1-coder/render-diff-main-vs-branch.txt` |
| issue proof (integration): t_abx.py checks 134-136 on the live roles.html: states shown, link texts under their links, click on the closed summary then snapshot shows (expanded) and its checkbox | pass | `r1-coder/integration.txt` |
| integration run t_abx.py at 472cfcc (136 PASS, 0 FAIL; incl. modal-first checks 70-71 whose dialog note position the name-only rule would have moved) | pass | `r1-coder/integration.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | Screen locked during the run: screen-state.txt shows com.apple.loginwindow frontmost; t_abx.py printed them NOT-EXERCISED. |
| main-vs-branch render of real Chrome 158 captures of all 29 local pages except jsdialog.html (default and --all): only roles.html differs, and only by the intended lines | pass | `r1-coder/render-diff-main-vs-branch.txt` |
| main-vs-branch integration regression run | not-exercised | The verifier's check; the coder ran the branch only (one lane-A run). |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (5)"], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 7b13f59: 653 passed | pass | `r1-verifier/unit.txt` |
| tests first: tests commit 800ea71 with origin/main ae01769's page.py: exactly the 4 new behaviour tests fail (4 failed, 649 passed) | pass | `r1-verifier/red.txt` |
| tests untouched after the tests commit: git log -p --first-parent --no-merges 800ea71..HEAD -- abx/tests stealth-check/t_abx.py is empty; vs main, test_snapshot.py and t_abx.py have 0 removed/changed lines; the one changed line (CONTRACT.md format_snapshot row, prose) is ruled accepted in DECISIONS.md | pass | `r1-verifier/tests-diff.txt` |
| issue proof, live: abx open + snapshot of roles.html on a throwaway Chrome lists gridcell 8 (disabled), 9 (selected), menuitemcheckbox Show carts (checked), menuitemradio Sort by time (checked), treeitem Lessons (expanded), DisclosureTriangle Price (expanded), the collapsed ones on their own lines, and each 'View details' link's visible text under it; main prints bare StaticText and no link text; after abx click on More filters the branch shows (expanded, focused), main still a bare StaticText; --find '2:30' finds the link on the branch, '(nothing matches)' on main | pass | `r1-verifier/live/diff.txt` |
| issue proof, unit level: the new unit tests on the real Chrome 158 capture ax_roles.json pass on the branch and fail on main | pass | `r1-verifier/red.txt` |
| integration t_abx.py at 7b13f59: checks 134-136 (#178) PASS in both runs; run 1 135 PASS 1 FAIL, rerun 135 PASS 1 FAIL, 5 not exercised (screen lock). The one FAIL both times is #164 V1's late-field check, open flake #209: its key list starts with the previous command's keyup ('u','e','latefield'); the diff touches no type/input code (no-new-tell.txt) and main's run failed the same mechanism one check later (#164 RV1 catching ('u','e','latefield2')) | pass | `r1-verifier/integration-rerun.txt` |
| main-vs-branch regression, full t_abx.py: origin/main ae01769 (git archive) 131 PASS 2 FAIL vs branch 135 PASS 1 FAIL; no check passes on main and fails on the branch except the #209 flake, which main fails in its sibling check; main's #34 FAIL is open flake #149 | pass | `r1-verifier/main-vs-branch-integration.txt` |
| main-vs-branch regression, same reproduction through the real CLI: main's and the branch's abx snapshot the same live tab of every local page except jsdialog.html: 25 pages identical; carousel, modal and ticker differ only by page motion between the two snapshots (rotating slide, ticking clock, re-rendered probe line); the verifier's own headless capture of all 29 pages renders identically with both page.py versions except roles.html | pass | `r1-verifier/live/diff.txt` |
| blast radius, static: verifier's own Chrome capture of the 29 local pages rendered with main and branch format_snapshot (default and --all): 56 identical renders, only roles.html differs | pass | `r1-verifier/render-diff-all-pages.txt` |
| no new automation tell: the abx/abx diff touches no CDP call; test_allowlist passes; TELLS.md, probe.js, test_allowlist.py untouched | pass | `r1-verifier/no-new-tell.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | Screen locked for every run: screen-state.txt, screen-state-rerun.txt, screen-state-main-run.txt show com.apple.loginwindow frontmost; t_abx.py printed them NOT-EXERCISED. The diff touches no launch or focus code. |

Findings:
- **V1** (should-fix) A filled <input type=date> (and time/datetime-local) gains a duplicate text line per field part: Chrome shows the month spinbutton's value as 1 but its text as "01", so the branch prints `- spinbutton "Month Month" = "1"` then `  - StaticText "01"`, and the same for the day. Main printed neither text line. No local page has a filled date input, so neither the unit tests nor the 29-page render diff saw it, yet date fields are the booking forms this issue is about. — hunt/render-diff.txt (hunt.json default: '+  - StaticText "01" [e70]', '+  - StaticText "02" [e72]'); hunt/render-branch.txt lines 34-37; page hunt/www/hunt.html #K
- **V2** (should-fix) A collapsed treeitem (aria-expanded=false) prints exactly like a leaf treeitem: `- treeitem "Back 9" [e41]` vs `- treeitem "Front 9" [e39]`. The issue lists `treeitem "Courses" [expanded False]` among the states that are lost and its Done-when asks that a collapsed treeitem print its expanded state; the branch meets that only under #105's 'absence = collapsed' convention, which is unambiguous for <summary> (always expandable) but not for treeitem, so an agent cannot tell which tree nodes it can open. — hunt/render-branch.txt lines 20-21 (hunt.html #D: Front 9 is a leaf, Back 9 has aria-expanded=false); abx/tests/test_snapshot.py test_grid_menu_tree_and_summary_list_their_states asserts ('treeitem','Courses'): None; expanded-false.txt (every node in the 29-page capture and hunt.json with AX expanded=false)

### rf1-coder — coder (fix wave rf1 after verify r1) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave rf1 after verify r1)", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (5)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 reproduced before the fix: format_snapshot at b239916 on real Chrome 158 captures prints the drawn text of date/time parts under them ("01", "02", "mm", "dd", "yyyy", "07", "05", "January"); main prints none of them | pass | `rf1-coder/hunt/repro-before.txt` |
| tests first: new test test_a_date_or_time_fields_parts_list_their_value_once (tests commit eb567ee, real Chrome 158 capture abx/tests/ax_dates.json of the new stealth-check/www/dates.html) fails at b239916's page.py on exactly those drawn-text lines (1 failed, 52 passed in test_snapshot.py) | pass | `rf1-coder/red.txt` |
| unit suite green on the branch at 7201245 (654 passed) | pass | `rf1-coder/unit.txt` |
| V1 fixed, unit level: r1 page.py vs rf1 on fresh captures of all 30 local pages (default and --all): only dates.html differs, and only by the drawn-text lines removed | pass | `rf1-coder/render-diff-r1-vs-rf1.txt` |
| V1 fixed on both hunt pages: r1-verifier hunt.json loses the "01"/"02" lines; rf1 values.json (filled/empty date, time, datetime-local, month, week, custom slider/spinbutton/combobox) renders every valued control as main does; vs main only the aria-labelled buttons' visible text is new (intended #178) | pass | `rf1-coder/hunt/render-diff.txt` |
| main-vs-branch render, all 30 local pages incl. dates.html (default and --all): only roles.html differs, by the intended #178 lines | pass | `rf1-coder/render-diff-main-vs-branch.txt` |
| main-vs-branch through the real CLI on one throwaway Chrome tab (r1 verifier's repro.py, port 9338): dates.html identical; roles.html shows the #178 states and link texts; every other page identical except the probe status line's ref (page re-render between the two snapshots) | pass | `rf1-coder/live/diff.txt` |
| integration t_abx.py at 7201245: 136 PASS, 0 FAIL, 5 not exercised; #178 checks 134-136 PASS | pass | `rf1-coder/integration.txt` |
| tests diff since tests commit 800ea71: test_snapshot.py and ax_dates.json have only added lines; the one changed line is the CONTRACT.md format_snapshot prose row (C1, needs the round-2 verifier's ruling) | pass | `rf1-coder/tests-diff.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | Screen locked during the run: screen-state.txt shows com.apple.loginwindow frontmost; t_abx.py printed them NOT-EXERCISED. The diff touches no launch or focus code. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (5)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 126e065: 654 passed | pass | `r2-verifier/unit.txt` |
| tests untouched: git log -p --first-parent --no-merges 800ea71..HEAD -- abx/tests stealth-check/t_abx.py; no merge on the branch; 0 removed/changed lines in test_snapshot.py and t_abx.py (13 lines added to test_snapshot.py, ax_dates.json new); the one changed line, the CONTRACT.md format_snapshot prose row (rf1 C1), ruled accepted by this verifier in DECISIONS.md | pass | `r2-verifier/tests-diff.txt` |
| V1 fixed, live through the real CLI: abx snapshot of stealth-check/www/dates.html (filled and empty date, time, month) on a throwaway Chrome is identical with main's and the branch's abx; the branch prints each part once as `spinbutton "Month Month" = "1"` with no "01"/"02"/"mm"/"dd"/"yyyy"/"07"/"05"/"January" text line (0 such lines in the transcript) | pass | `r2-verifier/live/diff.txt` |
| V1 fixed, render level on the verifier's own Chrome 158 captures: r1 page.py (b239916) vs HEAD differs only on dates.html, only by the drawn date/time text lines removed (30 local pages, default and --all) | pass | `r2-verifier/render-diff-r1-b239916-vs-head-pages.txt` |
| fix-wave rule on hunt pages (r1-verifier hunt.json, rf1-coder values.json, and this round's r2.html: aria-labelled link, <button name value>, ARIA combobox with listbox, combobox wrapping a textbox, contenteditable, file/color inputs, custom slider with text, gridcells, treeitem, menuitemradio, summary with aria-label): vs main no text line is added under any control that has an AX value, and every removed line is a StaticText that reappears as a control line or under one; <button value> has no AX value, so its visible text stays listed | pass | `r2-verifier/render-diff-main-ae01769-vs-head-hunt.txt` |
| issue proof, live: roles.html through the real CLI lists gridcell 8 (disabled) / 9 (selected), menuitemcheckbox Show carts (checked), menuitemradio Sort by time (checked), treeitem Lessons (expanded), DisclosureTriangle Price (expanded), collapsed ones on their own lines, both View details links' visible text under them; --find 2:30 finds the link (main: nothing matches); after abx click on More filters it shows (expanded, focused); main prints bare StaticText for all of these | pass | `r2-verifier/live/diff.txt` |
| main-vs-branch regression, same reproduction through the real CLI on one throwaway Chrome tab (port 9338): every local page except roles.html (and jsdialog.html, whose alert blocks commands) snapshots identically with main ae01769 and the branch, dates.html included | pass | `r2-verifier/live/diff.txt` |
| main-vs-branch render on the verifier's own capture of the 30 local pages (default and --all): only roles.html differs | pass | `r2-verifier/render-diff-main-ae01769-vs-head-pages.txt` |
| integration t_abx.py at 126e065: 134 PASS, 2 FAIL, 5 not exercised; #178 checks (date grid/menu/tree/summary states, link visible text, expanded after click) PASS; the 2 FAILs are #164 RV1 (open flake #209: its key list starts with the previous command's keyup ('u','e','latefield2')) and #34 (open flake #149), the same two checks that fail on main ae01769; the fix wave touches only _repeats in page.py | pass | `r2-verifier/integration.txt` |
| main-vs-branch integration by check name: main ae01769 (r1 verifier's run; origin/main still ae01769) 131 PASS 2 FAIL vs branch 134 PASS 2 FAIL; no check passes on main and not on the branch; the FAIL sets are identical; the 3 extra branch checks are #178's | pass | `r2-verifier/main-vs-branch-integration.txt` |
| no new automation tell: the fix wave's abx/abx diff is 4+/3- lines in page.py _repeats with no CDP call; TELLS.md, probe.js, test_allowlist.py untouched; test_allowlist passes | pass | `r2-verifier/no-new-tell.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | Screen locked: screen-state.txt and screen-state-live.txt show com.apple.loginwindow frontmost; t_abx.py printed them NOT-EXERCISED. The diff touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch at 6c7d378: 654 passed | pass | `r1-review/unit.txt` |
| tests untouched: since tests commit 800ea71 the only removed/changed line under abx/tests and t_abx.py is the CONTRACT.md format_snapshot prose row (ruled accepted by r1 and r2 verifiers in DECISIONS.md); no merge on the branch; 0 removed lines vs main in test_snapshot.py and t_abx.py | pass | `r1-review/tests-diff.txt` |
| issue proof, unit level, re-rendered at HEAD: ax_roles.json (real Chrome 158 capture of roles.html) prints gridcell 8 (disabled), 9 (selected), menuitemcheckbox Show carts (checked), menuitemradio Sort by time (checked), treeitem Lessons (expanded), DisclosureTriangle Price (expanded), collapsed ones on their own lines with no state, and both View details links' visible text under them | pass | `r1-review/render-head.txt` |
