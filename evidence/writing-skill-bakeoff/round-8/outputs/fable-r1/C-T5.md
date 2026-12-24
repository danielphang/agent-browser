## Code review, round 1: no blocking or should-fix findings

The review of this pull request (#243, for issue #174) found three nits and nothing that blocks a merge. No new issues.

The review covers commit c63cf64. Its code is identical to the commit the verifier tested (cdd03bf): `git diff --stat cdd03bf HEAD` outside `evidence/` is empty.

### What the change does

The change is a small, correct extension of `click_node`. A covered in-viewport point is wheeled toward its scroller's middle, with three exceptions:

- the cover spans the viewport (D9)
- the middle row hits the same node
- the last wheel left the point under the same cover

Frames around the element are judged in their frame.

I traced seven paths against the code and the tests: backdrop, mid-screen dialog, moving overlay, page end, pane-under-page-header, frame-under-page-header and frame-under-own-bar. Each path has a behaviour test that observes wheel/press events and scroll. None of these tests observes internals.

### Checks

- The full unit suite passes at c63cf64. `cd abx && uv run pytest -q` gives 623 passed, exit 0, with `test_allowlist` included (`unit.txt`).
- The test diff only adds lines. `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` has 0 removed or changed lines and 366 added across 5 test commits. The branch has no merge of origin/main, so no ruling is needed (`tests-untouched.txt`).
- No CDP method is added (`cdp-methods.txt`).
- The docs match the behaviour: `SKILL.md`, `DESIGN-abx.md`, `TELLS.md` (C11/D9) and `DECISIONS.md`.
- I did not run the integration suite `t_abx.py`. The verifier owns the lane-A run, one at a time. The round 3 verifier ran it at cdd03bf: 133 PASS, 0 FAIL. The 3 sticky checks and the probe "no scroll without wheel" pass (`../r3-verifier/integration.txt`).
- I read the issue proof and the main-vs-branch regression run and did not rerun them. The Done-when holds per the verifier's raw file `../r3-verifier/repro-branch.txt`:
  - A1: the header row is pressed at clientY 354 (scrollNoWheel 0).
  - A2: the footer row is pressed at 729 of 1459.
  - A3: the backdrop link is refused `covered by div` with 0 wheels and 0 mousedowns.

  The regression run is in `../r3-verifier/repro-main.txt`.

### Nits

1. The cover logic costs the reader more than it should (RV1, readability, reproduced). This is reader load only: the behaviour is correct and tested.
   - Location: `abx/abx/page.py:689-708` (`hit_cover`), 656-657 and 726-744 (`_wheel_toward`).
   - `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, described by one five-clause parenthetical docstring.
   - `around` is threaded down the recursion only to be carried back up and unpacked in `_wheel_toward`.
   - `_wheel_toward` is a motion helper, and it now also decides to refuse: the landing hit test returns False, and `click_node` reads `not await top._wheel_toward(...)` as "refuse".
   - A reader must open three functions to answer "when is a covered click refused without input?".
   - Fix: make the cover a NamedTuple `(frame, hit, around)` with one line per field. Split the `hit_cover` docstring into "returns (reason, cover)" plus "cover is None when ...". Optionally, return the area's middle from a small helper so the landing check sits in `click_node` next to the other refusals.

2. The pointer may park on a sticky header that opens a hover menu (RV2, correctness, not reproduced). This is an assumption.
   - Location: `abx/abx/page.py:745` (`at if around`).
   - For a cover in a frame around the element's frame (a page sticky header over an iframe), the pointer is parked on the click point under the cover, which is on the header itself.
   - Real sticky headers often open a hover menu. That menu can then cover the element after the wheel and turn a clickable target into a `covered by ...` refusal.
   - The post-move re-check means nothing wrong is pressed.
   - Fix: the coder reproduces first with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box, off the cover. Any page-document point gets the wheel without chaining.

3. The PR Scope line understates a change in refusal wording (RV3, docs, not reproduced). I inferred this from the code, and no test pins either wording.
   - Location: the PR body, Scope ("the cover wording (#2) are unchanged"), and `abx/abx/page.py:699-701`.
   - The case is an element in an in-process frame covered by a node of an outer frame. Its refusal used to read `covered (by something outside its frame)`.
   - The refusal now carries the outer frame's judgement. For a page backdrop over the frame, that is for example `covered by div`, or a named dialog with an outer-frame close ref.
   - `DECISIONS.md` records "named by that frame", but the PR Scope line says the wording is unchanged.
   - Fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".
