# Issue #178 — default snapshot: control states and visible text inside labelled controls

**Status: coder round 1 done. Verifier and reviewer rounds have not run yet.**

## What changed
- `abx/abx/page.py` `INTERACTIVE` gains `gridcell`, `menuitemcheckbox`, `menuitemradio`, `treeitem` and
  `DisclosureTriangle`, which is Chrome's role for `<summary>`. The default snapshot now prints these as
  `- gridcell "8" (disabled) [eN]`, `- menuitemcheckbox "Show carts" (checked) [eN]`,
  `- DisclosureTriangle "More filters" [eN]` and so on, where main printed a bare `- StaticText "8" [eN]`.
- `walk` now passes down the nearest kept control instead of an `in_control` flag. `_repeats` leaves out a
  StaticText under that control only when the control's name or AX value already says it, or when the text has no
  letter or digit. A link named "View details" by `aria-label` now keeps its visible `$45 · 2:30 PM · 4 spots` on the
  line under it.
- Docs: `skills/browser/SKILL.md` (role list, examples, the verify step), `DESIGN-abx.md`,
  `abx/tests/CONTRACT.md`, `DECISIONS.md`.

## Proof it works
- Real Chrome 158 AX capture of the new `stealth-check/www/roles.html`, rendered with main and with the branch:
  `r1-coder/render-diff-main-vs-branch.txt` (the `roles.json` section). Unit tests on the same capture
  (`abx/tests/ax_roles.json`) fail on main (`r1-coder/red.txt`) and pass on the branch (`r1-coder/unit.txt`).
- Live run (`r1-coder/integration.txt`, checks 134-136). On roles.html the default snapshot shows every state and
  both link texts. After `abx click` on the closed summary, the next snapshot shows
  `- DisclosureTriangle "More filters" (expanded, focused)` and the `Walking only` checkbox it reveals.
- Blast radius: on the 29 local pages captured (all but jsdialog.html, whose alert blocks a capture), in default
  and `--all` mode, only roles.html renders differently from main
  (`r1-coder/render-diff-main-vs-branch.txt`).

## Decisions made without you
- The text rule checks the control's name and value, and drops text with no letter or digit. The issue proposed
  checking the name alone. That rule would print 12 field values twice on fields.html and add a `×` line under every
  `aria-label="Close"` button (`r1-coder/render-diff-issue-rule.txt`). On drawermodal.html and headlessmodal.html the
  `×` line moves the dialog note past the line that t_abx.py checks 70/71 allow. See DECISIONS.md, #178 section.
- Collapsed or unticked items still show no state, as #105 decided. Matching is case-sensitive, as proposed.

## Unproven / not exercised
- Focus and frontmost checks: the screen was locked during the integration run (`r1-coder/screen-state.txt`).
- The main-vs-branch integration run is the verifier's job.
- Role names come from Chrome 158. Another Chrome version could name `<summary>` differently.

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
