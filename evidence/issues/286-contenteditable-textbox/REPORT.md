# #286 report: an editor with no ARIA role gets a textbox line

## What changed

On main, Chrome gives an editing host with no ARIA role the role `generic`. That covers a bare
`<div contenteditable>`, Quill's `.ql-editor`, and the `<body contenteditable>` of a TinyMCE or CKEditor 4 iframe.
The snapshot skips `generic`, so such an editor had no line in `abx snapshot`. A filled editor showed only
`- StaticText "has text"`, whose ref `type` refuses. An empty editor did not show at all. The agent had no way to type
there (`r1-coder/main-repro.txt`).

`format_snapshot.walk` (`abx/abx/page.py`) now prints a node as `textbox` when four things hold. Its AX properties carry
both `editable` and `focusable`. Its role is not already a control. It is not the document. The control it is listed
under is not editable. The line shows the editor's text as its value. The `type` path is unchanged, and no CDP method is added.

Fix waves:

- **rf1, V1 (blocking).** An editor holding more than 100 characters lost its text, and `--find` stopped finding words
  past the cut. Such an editor now keeps its text lines when its value is cut, as main listed them.
- **rf1, V2 (should-fix).** A focusable child inside an editor, such as a tabindex chip, printed a nested empty
  `textbox`. It now counts as part of its editor.
- **rf1, `--find` reads a line's value.** A short editor's text is now its value, so `--find "has text"` finds the editor.
- **rf2, R2V1 (blocking).** rf1 kept the text lines of every long field, so a long textarea or role=textbox editor
  pushed the form's buttons past the 12000-char cap. Now only an editor with no control role keeps its text past the
  cut. bigtextarea.html and bigrolebox.html render exactly as on main.

Docs: `skills/browser/SKILL.md` (the role sentence and `--find`), `DESIGN-abx.md` (snapshot), `DECISIONS.md`, and
`abx snapshot --help`.

## Proof

- **Done-when 1+2 (real CLI and t_abx).** On fields.html the bare div, the empty Quill editor and the iframe body get
  textbox lines. `type <ref> "hello"` exits 0 with `ok` on each, and the next snapshot shows the text as the value.
  t_abx checks 151 and 152 pass 3 of 3 runs in both r3 integration runs (`r3-verifier/integration-2.txt` lines 151-152).
  On main the editors have no line, and typing at the StaticText ref exits 1 with "not clickable"
  (`r3-verifier/e2e/regression-main-vs-branch.txt`).
- **Done-when 3 (unit).** The #286 cases were red before each fix and pass now. Fixtures ax_dates, ax_fields and
  ax_roles render identically on main and the branch (`r3-verifier/proof-unit.txt`, `r3-verifier/render-fixtures.txt`).
- **Main vs branch.** On the same pages and scripts, all 17 regression rows are no worse than main
  (`r3-verifier/e2e/regression-main-vs-branch.txt`).
- **Merge rule (3).** After `git merge origin/main` (already up to date at f1447eba), the full unit suite on macOS
  is 739 passed (`rebased-tests.txt`).
- **Test changes.** Since the tests commit b0b017f0, the branch's commits add 92 test lines and remove or change none.
  The branch has no merge commits, so nothing needs a ruling (`r3-verifier/tests-untouched.txt`,
  `r1-review/tests-untouched.txt`). The gatekeeper re-ran this check at 0982cecd with the same result.
- **Gates.** Verifier r3: pass. Reviewer r1: pass with three nits (`gates.txt`).

## Unproven or not exercised

- The focus and frontmost checks were not exercised. The screen was locked (com.apple.loginwindow) for every run
  (`r3-verifier/screen-state*.txt`). The diff does not touch launch or focus code (`chrome.py` is unchanged, and the
  `cli.py` change is a `--find` help string).
- r3 integration run 1 failed only the #34 popup check, the open flake #149, which main shows too. Run 2 at the same
  head is 198 PASS, 0 FAIL.
- Real editor libraries (Quill, TinyMCE, CKEditor 4) were not loaded. The test pages copy their markup.
- An editor nested in a `contenteditable=false` island of another editor gets no line of its own, as on main.

## Deferred

- #321, "Follow-up to #286": review nits R1-N1 (DESIGN-abx.md overstates the designMode value), R1-N2 (`_repeats`
  tests the raw role) and R1-N3 (`_url`/`_modal` could use `_props`). None changes behaviour (`r1-review/verdict.json`).
- R3V-N1 is the #34 flake, already tracked in #149.

## Decisions made without you

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Any role that is not a control is renamed, not only `generic`. A contenteditable heading now shows as `textbox`
  under the same ref.
- A designMode document's root is left out, so that editor gets one line, its body's.
- A focusable node counts as part of an editor when the control it is listed under is editable. Its AX parent is not
  used, because Chrome ignores some wrappers inside editors.
- `--find` also matches a line's value. This only adds hits.
- rf2 withdrew rf1's choice to list the text of a long textarea, input or role=textbox editor. Those render as on main.
- Gatekeeper: the three review nits were deferred to #321 rather than given a fix wave, because none changes behaviour.

## Evidence tables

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

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": ["main-vs-branch regression run on the fix wave's own diff: a textarea (bigtextarea.html) or a role=textbox contenteditable (bigrolebox.html) holding long text. Main lists the controls after it (Summary, Publish changes, Cancel / Send); the branch fills the 12000-char cap with the field's text lines and drops them (finding R2V1)"], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 6795657: 738 passed | pass | `r2-verifier/unit.txt` |
| tests untouched: every commit after the tests commit b0b017f0 (e19dc592, 32f80877) adds 71 test lines and removes or changes none; no merges in the branch; so no DECISIONS.md ruling is needed | pass | `r2-verifier/tests-untouched.txt` |
| issue proof, Done-when 1+2, real CLI on the branch (throwaway Chrome 9393, local fields.html): bare div, Quill editor and iframe body get textbox lines e110, e138, f1e141; `type <ref> ' hello'` exits 0 ok on each; the next snapshot shows 'has text hello', 'hello', 'hello' as their values. Main: no editor line, `type e99` (the StaticText ref) exits 1 'not clickable (not an element)' | pass | `r2-verifier/e2e/branch-summary.json` |
| issue proof, Done-when 1+2, integration t_abx #286 checks (lines 151-152): 3 textbox lines and type lands, 3 of 3 runs | pass | `r2-verifier/integration.txt` |
| issue proof, Done-when 3: the #286 unit cases (r1 and rf1) and every --find case pass (16 passed) | pass | `r2-verifier/proof-unit.txt` |
| issue proof, Done-when 3: fixtures ax_dates, ax_fields, ax_roles render identically with main's and the branch's page.py, default and --all; only ax_editors differs, by the editor lines | pass | `r2-verifier/render-fixtures.txt` |
| full integration at 6795657: 198 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0 | pass | `r2-verifier/integration.txt` |
| main-vs-branch regression run on r1's reproductions (V1, V2): rte-long iframe editor keeps its heading and both paragraphs under its textbox line, --find 'closed on public' hits on both; long.html --find zebra hits on both (walrus, heron, otter only on the branch); edges --find zebra hits on both; nested.html has no textbox nested under an editor except the <h2><span contenteditable> editor, a real editing host the rf1 unit test pins; type into the tab-child editor lands ('tab child Q') | pass | `r2-verifier/e2e/main-summary.json` |
| main-vs-branch regression run on the fix wave's own diff: a textarea (bigtextarea.html) or a role=textbox contenteditable (bigrolebox.html) holding long text. Main lists the controls after it (Summary, Publish changes, Cancel / Send); the branch fills the 12000-char cap with the field's text lines and drops them (finding R2V1) | fail | `r2-verifier/e2e/branch-summary.json` |
| no new automation tell: the fix wave adds or removes no CDP call; test_allowlist.py passes | pass | `r2-verifier/tells-allowlist.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked (frontmost com.apple.loginwindow in screen-state.txt and screen-state-e2e.txt); 5 checks reported NOT-EXERCISED in integration.txt lines 4, 210, 215-217 |

Findings:
- **R2V1** (blocking) The V1 fix keeps a control's text lines whenever its value is over 100 chars, for every control, not only the role-less editors this PR adds. A textarea or a role=textbox contenteditable (a wiki edit box, a Gmail-style compose body with a quoted thread) whose value passes 100 chars now lists its whole text, which main cut to 100 chars and dropped. A long one fills the default 12000-char snapshot and pushes out every control after it. bigtextarea.html (15.5k chars of source then Summary / Publish changes / Cancel): main 5 lines, 343 chars, 'Publish changes' listed; branch 136 lines, 11956 chars, '… truncated (110 more lines; use --max)', no Summary, Publish or Cancel. bigrolebox.html (150 quoted lines then Send): main 3 lines with Send; branch 97 lines, truncated, no Send. DECISIONS.md records the textarea part as additive ('lists the text … which main cut and dropped') but did not weigh the cap. — e2e/main-transcript.txt lines 292-301 vs e2e/branch-transcript.txt lines 352-492 (bigtextarea); e2e/main-rolebox-summary.json vs e2e/branch-rolebox-summary.json (bigrolebox); pages/bigtextarea.html, pages/bigrolebox.html

### rf2-coder — coder (fix wave rf2 after verifier r2) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave rf2 after verifier r2)", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R2V1 reproduced with the real abx CLI before the fix (throwaway Chrome 9396, local pages): at 7b6a8406 bigtextarea.html is 138 lines, truncated, with no Summary, Publish changes or Cancel, and bigrolebox.html is 97 lines, truncated, with no Send; main lists them in 6 and 4 lines | pass | `rf2-coder/e2e/head-summary.json` |
| test red before the fix: test_a_long_field_with_a_role_of_its_own_lists_only_its_cut_value fails at 7b6a8406's page.py (the textarea's and role box's text lines are listed) | pass | `rf2-coder/red.txt` |
| the new test pins main's output: it passes with origin/main f1447eba's page.py | pass | `rf2-coder/new-test-on-main-page.txt` |
| full unit suite with the fix (2ed498a8): 739 passed | pass | `rf2-coder/unit.txt` |
| issue proof (unit): every #286 case (r1, rf1, rf2) and every --find case pass (17 passed) | pass | `rf2-coder/proof-unit.txt` |
| issue proof (integration, t_abx #286 checks lines 151-152 at 2ed498a8): fields.html's 3 editors each get a textbox line and `type` lands in each, 3 of 3 runs, in both full runs | pass | `rf2-coder/integration-2.txt` |
| full integration run 2 at 2ed498a8: 198 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0 | pass | `rf2-coder/integration-2.txt` |
| full integration run 1 at 2ed498a8: 197 PASS, 1 FAIL, 5 not exercised; the one FAIL (line 155) is the #34 popup-during-wait check, the open flake #149 that main shows too (evidence/issues/188-upload-in-t-abx/r1-verifier/integration-main.txt line 146), in code this PR does not touch; it passes in run 2 at the same head | pass | `rf2-coder/integration.txt` |
| main-vs-branch regression run with the real abx CLI after the fix: bigtextarea.html and bigrolebox.html give main's lines (6 and 4, Summary / Publish changes / Cancel / Send listed, not truncated); long.html and rte-long.html keep the role-less editors' text lines and --find zebra / 'closed on public' reach them as on main; --find walrus / heron / otter list the field by its value where main found nothing | pass | `rf2-coder/e2e/fix-summary.json` |
| fixtures ax_dates, ax_fields, ax_roles render identically with main's and the fix's page.py, default and --all | pass | `rf2-coder/fixtures-main-vs-fix.txt` |
| rf2's own diff over ax_editors.json and 8 real Chrome 158 captures, 7b6a8406 vs the fix: identical except long.html's three text lines under the textarea, input and role box, which rf2 removes (main's output) | pass | `rf2-coder/render-head-vs-fix.txt` |
| main vs the fix over 8 real Chrome 158 captures: every StaticText line main lists and the fix lacks is inside a textbox value the fix shows whole; the other missing lines are r1's role renames | pass | `rf2-coder/lost-lines-main-vs-fix.txt` |
| tests untouched: every commit after the tests commit b0b017f0 only adds test lines (92 added, 0 removed or changed; no merges), so no DECISIONS.md ruling is needed | pass | `rf2-coder/tests-untouched.txt` |
| no new automation tell: rf2 adds or removes no CDP call; test_allowlist.py passes | pass | `rf2-coder/tells-allowlist.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked (frontmost com.apple.loginwindow in screen-state.txt, screen-state-2.txt, screen-state-repro.txt, screen-state-e2e.txt); 5 checks reported NOT-EXERCISED in integration.txt and integration-2.txt |

### r3-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at c8fd593e (code = 2ed498a8): 739 passed, exit 0 | pass | `r3-verifier/unit.txt` |
| tests untouched: the three commits after tests commit b0b017f0 that touch abx/tests or t_abx.py (e19dc592, 32f80877, 7d2192db) add 92 lines and remove or change none; no merges in the branch; so no DECISIONS.md ruling is needed | pass | `r3-verifier/tests-untouched.txt` |
| issue proof, Done-when 1+2, real abx CLI on the branch (throwaway Chrome 9397, local fields.html): the bare div, Quill editor and iframe body get textbox lines e110, e138, f1e141; `type <ref> ' hello'` exits 0 ok on each; the next snapshot shows 'has text hello', 'hello', 'hello'. Main: no editor line, typing at the StaticText ref e99 exits 1 'not clickable (not an element)' | pass | `r3-verifier/e2e/branch-summary.json` |
| issue proof, Done-when 1+2, t_abx #286 checks (lines 151-152): 3 textbox lines and type lands, 3 of 3 runs, in both integration runs | pass | `r3-verifier/integration-2.txt` |
| issue proof, Done-when 3: the #286 unit cases (r1, rf1, rf2) and every --find and value case pass (20 passed) | pass | `r3-verifier/proof-unit.txt` |
| issue proof, Done-when 3: fixtures ax_dates, ax_fields, ax_roles render identically with origin/main's and the branch's page.py, default and --all; only ax_editors differs, by the three editor lines | pass | `r3-verifier/render-fixtures.txt` |
| full integration at c8fd593e, run 2: 198 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0. Run 1 (integration.txt): 197 PASS, 1 FAIL on the #34 popup-during-wait check only, the open flake #149 that main shows with the same line (origin/main evidence/issues/188-upload-in-t-abx/r1-verifier/integration-main.txt:146); this PR changes only snapshot formatting and a --find help string, not wait or tab adoption | pass | `r3-verifier/integration-2.txt` |
| R2V1 re-check and main-vs-branch regression run (same pages, same scripts as r2): bigtextarea.html 5 lines / 343 chars with Summary, Publish changes and Cancel on both; bigrolebox.html 3 lines / 236 chars with Send on both; rte-long, long and edges --find reach the long role-less editors' text on both; walrus/heron/otter and 'san jose' found by value only on the branch; nested.html V2 holds (one indented textbox, the editable heading's). 17 of 17 rows OK, none worse than main | pass | `r3-verifier/e2e/regression-main-vs-branch.txt` |
| no new automation tell: the fix wave adds or removes no CDP call (grep of its abx/abx diff finds none); test_allowlist.py passes | pass | `r3-verifier/tells-allowlist.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | screen locked (frontmost com.apple.loginwindow in screen-state.txt, screen-state-integration.txt, screen-state-integration-2.txt, screen-state-e2e.txt); 5 checks reported NOT-EXERCISED in integration.txt and integration-2.txt (lines 4, 210, 215-217) |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["focus and frontmost checks in t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 63084b82 (PR head; branch merge-base == origin/main f1447eba): 739 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests untouched after tests commit b0b017f0: first-parent non-merge commits remove or change 0 lines in abx/tests and stealth-check/t_abx.py (only additions); no merge commits; the tests commit itself removes 0 lines, so no DECISIONS.md ruling is needed | pass | `r1-review/tests-untouched.txt` |
| issue proof (Done-when 1+2) re-read from the raw file, not re-run: t_abx checks 197/198 PASS in both r3 integration runs at c8fd593e (code = 2ed498a8, same as PR head's code), 3 textbox lines (has text / '' / f1 iframe body) and type 'hello' lands with the same refs, 3 of 3 runs; run 2 SUMMARY 198 PASS, 0 FAIL | pass | `r1-review/../r3-verifier/integration-2.txt` |
| focus and frontmost checks in t_abx.py | not-exercised | reviewer ran no integration run (lane A belongs to the verifier); the verifier's runs had the screen locked (r3-verifier/screen-state*.txt) |
