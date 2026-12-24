## Code review, round 1: no blocking or should-fix findings

The review of the sticky-bar click fix (PR #243, issue #174) found no blocking or should-fix findings. It found three nits and no new issues.

I reviewed the branch at commit c63cf64. Its code is the same as the commit the verifier ran (cdd03bf): `git diff --stat cdd03bf HEAD` outside `evidence/` is empty.

### What the change does

The change is a small, correct extension of `click_node`. A covered in-viewport point is wheeled toward its scroller's middle unless one of three things holds:

- the cover spans the viewport (D9)
- the middle row hits the same node
- the last wheel left the point under the same cover

Frames around the element are judged in their frame.

I traced seven paths against the code and the tests: backdrop, mid-screen dialog, moving overlay, page end, pane-under-page-header, frame-under-page-header and frame-under-own-bar. Each has a behaviour test that observes wheel/press events and scroll and leaves internals alone.

The change adds no CDP method (`cdp-methods.txt`). The docs match the behaviour: `SKILL.md`, `DESIGN-abx.md`, `TELLS.md` C11/D9 and `DECISIONS.md`.

### Checks

- The full unit suite passes at c63cf64. `cd abx && uv run pytest -q` gives 623 passed, exit 0, with `test_allowlist` included (`unit.txt`).
- The test diff only adds lines. `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` shows 0 removed or changed lines and 366 added across 5 test commits. The branch has no merge of `origin/main`, so no ruling is needed (`tests-untouched.txt`).
- I did not run the integration suite `t_abx.py`. The verifier owns the lane-A run, one at a time. The verifier's round-3 run at cdd03bf shows 133 PASS, 0 FAIL, with the 3 sticky checks and the probe "no scroll without wheel" passing (`../r3-verifier/integration.txt`).
- I read the issue proof and the main-vs-branch regression run and did not rerun them. The Done-when holds per the verifier's raw files. In `../r3-verifier/repro-branch.txt`:
  - A1 presses the header row at clientY 354 (scrollNoWheel 0).
  - A2 presses the footer row at 729 of 1459.
  - A3 refuses the backdrop link with `covered by div`, 0 wheels and 0 mousedowns.

  The regression run is in `../r3-verifier/repro-main.txt`.

### Nits

1. **`hit_cover` and `_wheel_toward` are hard to read (RV1).** The behaviour is correct and tested, so this is reader load only. It is at `abx/abx/page.py:689-708`, `656-657` and `726-744`.
   - `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, and one five-clause parenthetical docstring describes it.
   - `around` is threaded down the recursion only to be carried back up and unpacked in `_wheel_toward`.
   - `_wheel_toward` is a motion helper, and it now also makes the refuse decision: the landing hit test returns False, and `click_node` reads `not await top._wheel_toward(...)` as "refuse".
   - A reader must open three functions to answer "when is a covered click refused without input?".

   Fix: make the cover a NamedTuple `(frame, hit, around)` with one line per field. Split the `hit_cover` docstring into "returns (reason, cover)" plus "cover is None when ...". Optionally, return the area's middle from a small helper so the landing check sits in `click_node` next to the other refusals.

2. **The pointer may park on a sticky header that opens a hover menu (RV2).** This is an assumption, and I did not reproduce it. The post-move re-check means nothing wrong is pressed.
   - When the cover is in a frame around the element's (a page sticky header over an iframe), the pointer is parked on the click point under the cover, which is the header itself (`abx/abx/page.py:745`, `at if around`).
   - Real sticky headers often open a hover menu.
   - That menu can then cover the element after the wheel and turn a clickable target into a `covered by ...` refusal.

   Fix: the coder reproduces first with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box. Any page-document point gets the wheel without chaining.

3. **The PR Scope line understates a wording change for frame covers (RV3).** I inferred this from the code (`abx/abx/page.py:699-701`), and no test pins either wording.
   - The Scope line in the PR body says "the cover wording (#2) are unchanged".
   - A refusal for an element in an in-process frame covered by a node of an outer frame used to read `covered (by something outside its frame)`.
   - It now carries the outer frame's judgement. For a page backdrop over the frame, that is for example `covered by div`, or a named dialog with an outer-frame close ref.
   - `DECISIONS.md` already records "named by that frame".

   Fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".
