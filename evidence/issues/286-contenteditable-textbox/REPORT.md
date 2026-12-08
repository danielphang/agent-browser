# #286 report: an editor with no ARIA role gets a textbox line

## What changed

On main, Chrome's `generic` role for an editing host with no ARIA role (a bare `<div contenteditable>`, Quill's
`.ql-editor`, the `<body contenteditable>` of a TinyMCE or CKEditor 4 iframe) gave it no line in `abx snapshot`.
The agent saw only `- StaticText "has text"`, whose ref `type` refuses, and an empty editor not at all, so it could not
type there (`r1-coder/main-repro.txt`).

`format_snapshot.walk` (`abx/abx/page.py`, +9) now prints a node whose AX properties carry both `editable` and
`focusable` as `textbox`, when its role is not already a control and it is not the document. Chrome 158 marks exactly
the editing host that way; the paragraphs, text and line breaks inside it, and a text input's inner wrapper, are
`editable` only (`r1-coder/ax-editable-nodes.txt`, `r1-coder/ax_shapes.json`). The line carries the host's text as its
value, so the text under it gets no line of its own. The `type` path is unchanged and needs no new CDP method.

Docs: `skills/browser/SKILL.md` (role sentence), `DESIGN-abx.md` (snapshot), `DECISIONS.md`.

## Proof (Done-when)

| Done-when | result | evidence |
|---|---|---|
| fields.html's role-less contenteditable div, empty Quill editor and iframe-body editor each get a `textbox` line in the default snapshot (t_abx check 197, 3 of 3 runs) | pass | `r1-coder/integration-2.txt` line 151 |
| `abx type <ref> "hello"` into each exits 0 with `ok` and the next snapshot shows the text as that line's value (check 198, 3 of 3 runs) | pass | `r1-coder/integration-2.txt` line 152 |
| A unit case in test_snapshot.py over a real Chrome 158 capture covers it; red before the fix | pass | `r1-coder/proof-unit.txt`, `r1-coder/red.txt` |
| Existing fixture outputs unchanged: ax_fields, ax_roles, ax_dates render identically on main and the branch, default and `--all` | pass | `r1-coder/render-diff-main-vs-branch.txt` |
| Full `t_abx.py` at aea3658b: 198 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked) | pass | `r1-coder/integration-2.txt` line 635 |

## Decisions made without you

Recorded in `DECISIONS.md` ("An editing host with no control role is a textbox line"):

- Any role that is not a control is renamed, not only `generic`. A `<p contenteditable>` and a named
  `<section contenteditable>` had no line on main either. A contenteditable heading, `heading` on main, is now a
  `textbox` line under the same ref (`r1-coder/shapes-render-main-vs-branch.txt`).
- A designMode document's root is editable and focusable too; it is left out, so that editor gets one line, its body's.

## Unproven or not exercised

- Focus and frontmost checks: the screen was locked for both runs (`r1-coder/screen-state.txt`).
- Integration run 1 (same code) failed one check outside this change, the #164 RV1 type-ahead check
  (`r1-coder/integration.txt` line 37): its key window caught the previous command's last keyup, the #209 mechanism,
  with the same FAIL line on main in `evidence/issues/173-lsof-timeout/r1-verifier/integration-main-1.txt`. Run 2
  passed it (`r1-coder/integration-2.txt` line 37).
- Real editor libraries (Quill, TinyMCE, CKEditor 4) were not loaded; the test page reproduces their markup.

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
