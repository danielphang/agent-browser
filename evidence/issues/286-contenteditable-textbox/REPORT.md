# #286 report: an editor with no ARIA role gets a textbox line

## What changed

On main, Chrome's `generic` role for an editing host with no ARIA role (a bare `<div contenteditable>`, Quill's
`.ql-editor`, the `<body contenteditable>` of a TinyMCE or CKEditor 4 iframe) gave it no line in `abx snapshot`.
The agent saw only `- StaticText "has text"`, whose ref `type` refuses, and an empty editor not at all, so it could not
type there (`r1-coder/main-repro.txt`).

`format_snapshot.walk` (`abx/abx/page.py`) now prints a node whose AX properties carry both `editable` and `focusable`
as `textbox`, when its role is not already a control, it is not the document, and the control the snapshot lists it
under is not editable. The line carries the editor's text as its value. The `type` path is unchanged and needs no new
CDP method.

Fix wave rf1, after verifier r1:

- **V1 (blocking).** An editor holding more than 100 characters lost its text: its line cut the value, and the text
  lines under it were dropped, so `snapshot --find` no longer found a word past the cut. A control's value now stands
  in for the text under it only when the line shows the whole value, so that text keeps its lines, as on main
  (`rf1-coder/render-head-vs-fix.txt`, `rf1-coder/e2e/branch-summary.json`).
- **V2 (should-fix).** Editable and focusable also marks a focusable element inside an editor (a tabindex child, a
  mention chip), which printed a nested empty `textbox` and its text again. Such a node sits under an editable
  control and is now part of that editor (`rf1-coder/render-head-vs-fix.txt`, nested.html). r1's claim that the pair
  picks exactly one node per editor was wrong; `DECISIONS.md` and `DESIGN-abx.md` now say what holds.
- **`--find` reads a line's value too.** A short editor's text is its value, with no text line under it, so
  `--find "has text"` found main's text line and nothing on r1. It now finds the editor, and a filled field by what
  it holds (`rf1-coder/find-main-head-fix.txt`, `rf1-coder/e2e/`).

Over 8 real Chrome 158 captures, every text line main's snapshot has and the branch's lacks is inside a textbox value
the branch shows whole, and `--find` on that text lists the textbox (`rf1-coder/lost-lines-main-vs-fix.txt`). The other
lines it lacks are the role renames listed under decisions.

Docs: `skills/browser/SKILL.md` (role sentence, cut values, `--find`), `DESIGN-abx.md` (snapshot), `DECISIONS.md`,
`abx snapshot --help`.

## Proof (Done-when)

| Done-when | result | evidence |
|---|---|---|
| fields.html's role-less contenteditable div, empty Quill editor and iframe-body editor each get a `textbox` line in the default snapshot (t_abx check 197, 3 of 3 runs) | pass | `rf1-coder/integration.txt`, `-2.txt`, `-3.txt` line 151 |
| `abx type <ref> "hello"` into each exits 0 with `ok` and the next snapshot shows the text as that line's value (check 198, 3 of 3 runs) | pass | `rf1-coder/integration.txt`, `-2.txt`, `-3.txt` line 152 |
| Unit cases in test_snapshot.py cover it (a real Chrome 158 capture, and rf1's long editor, focusable child and `--find` cases); red before each fix | pass | `rf1-coder/proof-unit.txt`, `r1-coder/red.txt`, `rf1-coder/red.txt`, `rf1-coder/red-find.txt` |
| Existing fixture outputs unchanged: ax_fields, ax_roles, ax_dates render identically on main and the branch, default and `--all` | pass | `rf1-coder/fixtures-main-vs-fix.txt` |

## Decisions made without you

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Any role that is not a control is renamed, not only `generic`. A `<p contenteditable>` and a named
  `<section contenteditable>` had no line on main either. A contenteditable heading, `heading` on main, is now a
  `textbox` line under the same ref (`r1-coder/shapes-render-main-vs-branch.txt`).
- A designMode document's root is editable and focusable too; it is left out, so that editor gets one line, its body's.
- rf1: a focusable node is part of an editor when the control it is listed under is editable, not when its AX parent
  is (the verifier's proposal), because Chrome ignores some wrappers inside an editor and an ignored node carries no
  properties.
- rf1: the text of a textarea, input or role=textbox editor whose value is over 100 characters is now listed under
  its line too, which main cut and dropped (`rf1-coder/render-main-vs-fix.txt`, long.html).
- rf1: `--find` also matches a line's value. It only adds hits; refs, urls and states are still not matched.

## Unproven or not exercised

- Focus and frontmost checks: the screen was locked for every run (`rf1-coder/screen-state*.txt`).
- No rf1 integration run was clean. Each of the 3 runs at 4e5fb688 failed one check, a different one each time, all
  open flakes in code this PR does not touch: #164 V1 (run 1, `rf1-coder/integration.txt` line 36) and #164 RV1 (run 2,
  `rf1-coder/integration-2.txt` line 37) caught the previous command's last keyup (#209); #34's popup missed its wait
  (run 3, `rf1-coder/integration-3.txt` line 155; #149). Main shows the same FAIL lines
  (`evidence/issues/173-lsof-timeout/r1-verifier/integration-main-1.txt` line 38,
  `evidence/issues/188-upload-in-t-abx/r1-verifier/integration-main.txt` line 146). 195 checks passed in all 3 runs and
  the other 3 in 2 of 3 (`rf1-coder/runs-union.txt`).
- An editor nested in a `contenteditable=false` island of another editor gets no line of its own; its text stays in
  the outer editor's value. It had no line on main either.
- Real editor libraries (Quill, TinyMCE, CKEditor 4) were not loaded; the test pages reproduce their markup.

## Gates

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit b0b017f0 with main's page.py: the 2 new test_snapshot.py cases fail on the missing textbox lines (the capture renders `- StaticText "has text" [e98]` and no editor line; a <p contenteditable> renders as StaticText); 733 pass | pass | `r1-coder/red.txt` |
| reproduction on main's format_snapshot over a real Chrome 158 capture of the new fields.html: default snapshot has no line for the bare div, the Quill editor or the iframe (its `- iframe` line dropped); --all shows the iframe body only as `generic` | pass | `r1-coder/main-repro.txt` |
| full unit suite with the fix (aea3658b): 735 passed | pass | `r1-coder/unit.txt` |
| issue proof (unit, Done-when): test_an_editor_with_no_aria_role_is_a_textbox and test_only_the_editing_host_is_a_textbox pass at aea3658b, with the existing real-capture tests (ax_fields, ax_roles, ax_dates) | pass | `r1-coder/proof-unit.txt` |
| issue proof (integration, Done-when, t_abx checks 197 and 198, run 2 at aea3658b): fields.html's bare div, Quill editor and iframe body each get a textbox line, the iframe one under its `- iframe` line; `type` into each exits 0 with ok and the next snapshot shows `has text hello`, `hello`, `hello` on the same refs, 3 of 3 runs | pass | `r1-coder/integration-2.txt` |
| full integration run 2 at aea3658b: 198 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0 | pass | `r1-coder/integration-2.txt` |
| tests untouched after the tests commit: `git diff b0b017f0 -- abx/tests stealth-check/t_abx.py` is empty | pass | `r1-coder/tests-diff.txt` |
| main vs branch regression: format_snapshot of every captured fixture in abx/tests (ax_dates, ax_fields, ax_roles), default and --all, is identical on main and the branch; only ax_editors.json differs, by the 3 editor lines | pass | `r1-coder/render-diff-main-vs-branch.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked (frontmost com.apple.loginwindow, screen-state.txt); 5 checks reported NOT-EXERCISED in integration.txt and integration-2.txt |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": ["main-vs-branch regression run, an editor that holds more than 100 characters (TinyMCE-shaped iframe body, a bare div, a contenteditable <body>): main's snapshot lists all the text and `snapshot --find` finds it; the branch cuts it to a 100-char value and drops the text lines (finding V1)"], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 1, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 52c1c0ef: 735 passed | pass | `r1-verifier/unit.txt` |
| tests untouched: git diff b0b017f0 HEAD -- abx/tests stealth-check/t_abx.py is empty; the tests commit itself only adds lines (0 removed), so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-untouched.txt` |
| issue proof, Done-when 1+2 (integration, t_abx checks 197 and 198, my run 2 at 52c1c0ef): the bare div, the Quill editor and the iframe body each get a textbox line (iframe one under its iframe line); type 'hello' into each exits 0 with ok and the next snapshot shows 'has text hello', 'hello', 'hello' on the same refs, 3 of 3 runs. Also PASS in my run 1 (integration.txt lines 152-153) | pass | `r1-verifier/integration-2.txt` |
| issue proof, Done-when 3 (unit): the 2 new test_snapshot.py cases pass at HEAD | pass | `r1-verifier/proof-unit.txt` |
| issue proof, Done-when 3 (unit): the same 2 cases fail with origin/main's page.py (red for the right reason: no textbox lines) | pass | `r1-verifier/red-on-main.txt` |
| issue proof, Done-when 3: existing fixtures ax_dates, ax_fields, ax_roles render identically on main and the branch, default and --all (only ax_editors.json differs, by the editor lines) | pass | `r1-verifier/render-diff-fixtures.txt` |
| full integration run 2 at 52c1c0ef: 198 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0. Run 1 (same head) was 197 PASS, 1 FAIL: the #164 RV1 check caught the previous command's stale keyup ('u','e','latefield2'), the open #209 mechanism, which main also shows (evidence/issues/173-lsof-timeout/r1-verifier/integration-main-1.txt line 38) | pass | `r1-verifier/integration-2.txt` |
| full integration run 1 at 52c1c0ef: 197 PASS, 1 FAIL; the one FAIL is the #164 RV1 check catching the previous command's stale keyup ('u','e','latefield2'), the open #209 flake main also shows; checks 197/198 PASS. Recorded as a pass because run 2 at the same head is clean and the failing check covers code this PR does not touch | pass | `r1-verifier/integration.txt` |
| main-vs-branch regression run, main side: the issue's reproduction with the real abx CLI (throwaway Chrome 9388, local fields.html): no editor line; `type <StaticText ref>` fails 'not clickable (not an element)'; raw commands in e2e/main-transcript.txt | pass | `r1-verifier/e2e/main-summary.json` |
| main-vs-branch regression run, branch side: 3 textbox lines; type into each is ok; the next snapshot and `text` show the text; `type --clear` replaces it; raw commands in e2e/branch-transcript.txt | pass | `r1-verifier/e2e/branch-summary.json` |
| main-vs-branch regression run, an editor that holds more than 100 characters (TinyMCE-shaped iframe body, a bare div, a contenteditable <body>): main's snapshot lists all the text and `snapshot --find` finds it; the branch cuts it to a 100-char value and drops the text lines (finding V1) | fail | `r1-verifier/rte-long-render.txt` |
| no new automation tell: the diff adds no CDP call (abx/abx/page.py +9, pure formatting); test_allowlist.py passes; probe-wide stealth checks pass in integration-2.txt | pass | `r1-verifier/tells-allowlist.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked (frontmost com.apple.loginwindow in screen-state.txt and screen-state-2.txt); 5 checks reported NOT-EXERCISED in integration.txt and integration-2.txt |

Findings:
- **V1** (blocking) Renaming an editing host to textbox gives it the host's whole text as a value, which _extra cuts at 100 chars, and _repeats then drops every text line inside it. An editor that already holds content loses that content from `snapshot`: in the issue's own target shape (TinyMCE/CKEditor 4 iframe body holding a post) main lists the heading and both paragraphs in full, the branch shows `textbox "Rich Text Area" = "Opening hours We are open ... ten unti…"` and the rest of the post is gone. A contenteditable <body> loses the whole page's text the same way. `snapshot --find zebra` / `--find walrus` matches on main and prints `(nothing matches ...)` on the branch, because --find reads role and name, not value. An agent editing or proofreading existing content in these editors reads less on the branch than on main (`text` still has it). — rte-long-render.txt (main 3 text lines, branch 100-char value); edges-render.txt (edges.html #long, bodyce.html); e2e/main-transcript.txt line 368 vs e2e/branch-transcript.txt line 620 (--find walrus); e2e/branch-transcript.txt line 347 (--find zebra)
- **V2** (should-fix) editable+focusable is not only the editing host: a focusable element inside an editor (`<div contenteditable><div tabindex=0>tab child</div></div>`, e.g. a mention chip or widget with tabindex) is editable and focusable too, so the snapshot prints a second, nested `textbox "" [e65]` with no value under the host, and its text again as a StaticText line. The coder's ax-editable-nodes.txt had no such node, so the claim that the pair marks exactly one node per editor was never tested. In every capture I made the real hosts (20 on edges.html, the designMode body, the contenteditable <body>, fields.html's 3) have a parent AX node that is not editable; the tabindex child is the only one whose parent is editable. — edges-render.txt (edges.html diff: `- textbox "" = "tab child" [e44]` then `  - textbox "" [e65]` then `    - StaticText "tab child" [e18]`); host-parents.txt line 19 (backend 65, parent backend 44 editable=richtext)

### rf1-coder — coder (fix wave rf1 after verifier r1) round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder (fix wave rf1 after verifier r1)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the V1/V2 fix: the 2 added cases fail at 983357b6's page.py (long editor: only the cut textbox line, its text lines dropped; tabindex child: nested `textbox "" [e48]`) | pass | `rf1-coder/red.txt` |
| test red before the --find fix: test_find_reads_a_value fails at d55b1dc9 (`(nothing matches "HAS TEXT")`) | pass | `rf1-coder/red-find.txt` |
| full unit suite at 4e5fb688: 738 passed | pass | `rf1-coder/unit.txt` |
| issue proof (unit): the 2 r1 #286 cases, the 3 rf1 cases and every --find case pass at 4e5fb688 (16 passed) | pass | `rf1-coder/proof-unit.txt` |
| issue proof (integration, t_abx checks 197 and 198 at 4e5fb688): fields.html's 3 editors each get a textbox line and `type` lands in each, 3 of 3 runs, in each of 3 full runs (lines 151-152) | pass | `rf1-coder/integration.txt` |
| full integration at 4e5fb688, 3 runs (screen locked): each run 197 PASS, 1 FAIL, 5 not exercised; 195 checks passed in every run and every other check in 2 of 3; each run's one FAIL is a different known open flake in code this PR does not touch, also seen on main: #164 V1 and #164 RV1 key window (#209), #34 popup timing (#149) | pass | `rf1-coder/runs-union.txt` |
| tests untouched: git diff b0b017f0 HEAD -- abx/tests stealth-check/t_abx.py is 71 added lines, 0 removed or changed, so no DECISIONS.md ruling is needed | pass | `rf1-coder/tests-diff.txt` |
| main-vs-branch regression run with the real abx CLI (throwaway Chrome 9392, local pages): every --find that main answers with an editor's text line the branch answers too (has text, zebra x2, closed on public), plus walrus/heron/san jose that main misses; rte-long keeps main's heading and both text lines under the textbox; nested.html has no nested textbox lines and `type` into the tab-child editor lands (`tab child Q`) | pass | `rf1-coder/e2e/branch-summary.json` |
| main-vs-branch regression over 8 real Chrome 158 captures: every StaticText line main lists and the branch lacks is inside a textbox value the branch shows whole, and --find on its text lists that textbox; the other missing lines are the r1 role renames | pass | `rf1-coder/lost-lines-main-vs-fix.txt` |
| existing fixtures render identically on main and 4e5fb688 (ax_dates, ax_fields, ax_roles), and ax_editors identically on r1 and 4e5fb688, default and --all | pass | `rf1-coder/fixtures-main-vs-fix.txt` |
| no new automation tell: the diff adds or removes no CDP call; test_allowlist.py passes | pass | `rf1-coder/tells-allowlist.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked (frontmost com.apple.loginwindow in screen-state.txt, screen-state-2.txt, screen-state-3.txt); 5 checks reported NOT-EXERCISED in each run |
