**Code review, round 1: no blocking or should-fix findings, three nits, and no new issues.** The review covers PR #243 (issue #174) at `c63cf64`. The code is identical to `cdd03bf`, which the round 3 verifier ran: `git diff --stat cdd03bf HEAD` is empty outside `evidence/`.

## What the change does

The change is a small, correct extension of `click_node`. When the click point is in the viewport but covered, the page is wheeled so the point moves toward the middle of its scroller. The click is refused without that wheel in three cases:

- the cover spans the viewport (D9);
- the middle row hits the same node;
- the last wheel left the point under the same cover.

Frames around the element are judged in their own frame.

I traced seven paths against the code and the tests: backdrop, mid-screen dialog, moving overlay, page end, pane under a page header, frame under a page header, and frame under its own bar. Each has a behaviour test that observes wheel and press events and scroll, without reaching into internals.

## Checks

Run in this review:

- **Unit suite at `c63cf64`:** `cd abx && uv run pytest -q` gave 623 passed, exit 0, `test_allowlist` included (`unit.txt`).
- **Existing tests untouched:** the branch history for `abx/tests` and `stealth-check/t_abx.py` has 0 removed or changed lines and 366 added lines across 5 test commits. The branch has no merge of `origin/main` (`tests-untouched.txt`).
- **No CDP method added** (`cdp-methods.txt`).
- **Docs match the behaviour:** `SKILL.md`, `DESIGN-abx.md`, `TELLS.md` (C11/D9), and `DECISIONS.md`.

Read from the round 3 verifier's raw files and not rerun:

- **Integration `t_abx.py`:** 133 PASS, 0 FAIL at `cdd03bf`. The 3 sticky checks and the probe-wide "no scroll without wheel" check pass (`../r3-verifier/integration.txt`). I did not run it because the verifier owns the lane-A run, one at a time.
- **Issue proof** (`../r3-verifier/repro-branch.txt`), which matches the Done-when:
  - A1: the header row was pressed at clientY 354, with `scrollNoWheel` 0.
  - A2: the footer row was pressed at 729 of 1459.
  - A3: the backdrop link was refused with `covered by div`, with 0 wheels and 0 mousedowns.
- **Main-vs-branch regression run:** in `../r3-verifier/repro-main.txt`.

## Nits

**1. Reader load in `hit_cover` and `_wheel_toward` (RV1)**, `abx/abx/page.py:689-708`, `656-657`, `726-744`. Behaviour is correct and tested.

- `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, described by one five-clause parenthetical docstring.
- `around` is threaded down the recursion only to be carried back up and unpacked in `_wheel_toward`.
- `_wheel_toward` is a motion helper, but it now also makes the refuse decision: it returns False when the landing hit test finds the same node. `click_node` then reads `not await top._wheel_toward(...)` as "refuse".
- A reader must open three functions to answer "when is a covered click refused without input?".
- Suggested fix: make the cover a NamedTuple `(frame, hit, around)` with one line per field, and split the `hit_cover` docstring into "returns (reason, cover)" plus "cover is None when ...". Optionally, return the area's middle from a small helper so the landing check sits in `click_node` next to the other refusals.

**2. Pointer parked on an outer-frame header (RV2)**, `abx/abx/page.py:745` (`at if around`). This is an assumption and was not reproduced.

- When the cover is in a frame around the element's frame (a page sticky header over an iframe), the pointer is parked on the click point under the cover, which is the header itself.
- Real sticky headers often open a hover menu. That menu could cover the element after the wheel and turn a clickable target into a `covered by ...` refusal.
- The post-move re-check means nothing wrong is pressed.
- Suggested fix: the coder reproduces first with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box, since any page-document point gets the wheel without chaining.

**3. PR Scope line understates a wording change (RV3)**, PR #243 body and `abx/abx/page.py:699-701`. This is inferred from code, and no test pins either wording.

- A refusal for an element in an in-process frame covered by a node of an outer frame used to read `covered (by something outside its frame)`.
- It now carries the outer frame's judgement. For a page backdrop over the frame, that is for example `covered by div`, or a named dialog with an outer-frame close ref.
- `DECISIONS.md` records "named by that frame", but the PR Scope line says "the cover wording (#2) are unchanged".
- Suggested fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".
