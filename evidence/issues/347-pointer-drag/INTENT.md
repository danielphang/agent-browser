# #347 `abx drag`: press, move and release the pointer

**Goal.** An agent can drag with the pointer: reorder a list that sorts on pointer events, pan a map, or move a
slider thumb that takes no keys. The new command is `abx drag <ref> --to <ref>` (drop onto another element of the
snapshot) or `abx drag <ref> --by <dx> <dy>` (move the pointer that many CSS px). abx takes the pointer to the source
ref the way `click` does, with the same guards (hidden, covered, disabled, wheel into view). It sends `mousePressed`
with `buttons=1`, then `mouseMoved` events with `buttons=1` along a `human.mouse_path` curve at hand speed, then
`mouseReleased` at the drop point. Only `Input.dispatchMouseEvent`, so the CDP allowlist does not change. Pacing
counts a drag as one act, and `--dialog` answers a dialog the drop opens, as for `click`.

Before any input, abx refuses a source whose element, or an ancestor, has `draggable="true"`:
`error: drag: this page uses HTML5 drag-and-drop, which abx does not drive`, exit 1. Links and images are draggable
in Chrome without the attribute; a spike measures what a pointer drag on one does, and DECISIONS.md records it with
the rule abx follows.

**Out of scope.** HTML5 drag-and-drop (`Input.dispatchDragEvent`, DECISIONS.md "Out of scope" under #8). Dragging past
the viewport edge, and wheeling or auto-scrolling during a drag. Touch input. Real websites.

**Done when / proof.**
- A new fixture, `stealth-check/www/drag.html`, loads `probe.js` and has (a) a list sorted with pointer events only,
  (b) a list sorted with HTML5 `draggable=true`, (c) a map that pans on a pointer drag and shows its offset, and
  (d) a slider thumb that moves on a pointer drag and ignores keys.
- (a) `abx drag <Task 3> --to <Task 1>` leaves the order 3, 1, 2, 4, 3 of 3 fresh loads. The probe shows one trusted
  pointerdown, at least 10 trusted pointermoves with `buttons=1` on a curved path at hand speed, and one trusted
  pointerup.
- (c) `--by` changes the map's offset by the requested delta, within 10 px. (d) a 200 px drag on the thumb changes
  its value by the matching amount, within one step.
- (b) abx exits 1 with the refusal, and the probe shows no mousedown.
- A drop that opens a confirm: dismissed by default, accepted with `--dialog accept`, as `click` does.
- `abx/tests/test_allowlist.py` passes unchanged. A unit test shows a drag takes one pacing slot.
- SKILL.md documents the command and adds it to the act-command list. DESIGN-abx.md and TELLS.md describe its
  timing and path.
- Unit suite green; the full `stealth-check/t_abx.py` run (lane A: CDP 9335, web 8771) passes with the new checks.

**Tier.** High by the workflow's rule: a new kind of pointer input. This file is the design note; it was written
before code, and no fresh agent reviewed it before code (this coder has no agent tool). The coder writes the failing
tests first. The screen was locked at the start (`r1-coder/screen-state-start.txt`), so focus checks will be
not-exercised.
