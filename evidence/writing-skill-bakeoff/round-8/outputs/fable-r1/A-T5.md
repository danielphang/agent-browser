## Review round 1: sticky bar click fix (PR #243, issue #174)

This review found no blocking or should-fix findings. It found three nits, listed below, and no new issues.

I reviewed the branch at `c63cf64`. The code is the same as the commit the verifier checked (`cdd03bf`): `git diff --stat cdd03bf HEAD` outside `evidence/` is empty.

### What the change does

The change is a small, correct extension of `click_node`. A covered in-viewport point is wheeled toward its scroller's middle, with three exceptions:

- the cover spans the viewport (D9)
- the middle row hits the same node
- the last wheel left the point under the same cover

Frames around the element are judged in their frame.

I traced seven paths against the code and the tests: backdrop, mid-screen dialog, moving overlay, page end, pane-under-page-header, frame-under-page-header and frame-under-own-bar. Each is covered by a behaviour test that observes wheel/press events and scroll.

The docs match the behaviour (`SKILL.md`, `DESIGN-abx.md`, `TELLS.md` C11/D9, `DECISIONS.md`). No CDP method is added (`cdp-methods.txt`).

### Checks

- The full unit suite passes at `c63cf64`: `cd abx && uv run pytest -q` gives 623 passed, exit 0, with `test_allowlist` included (`unit.txt`).
- The existing tests are untouched (`tests-untouched.txt`). `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` shows 0 removed or changed lines and 366 added lines across 5 test commits. The branch has no merge of `origin/main`, so no ruling is needed.
- I did not run the integration suite `t_abx.py`. The verifier owns the lane-A run, one at a time. The round 3 verifier ran it at `cdd03bf`: 133 PASS, 0 FAIL, with the 3 sticky checks and the probe 'no scroll without wheel' passing (`../r3-verifier/integration.txt`).
- I read the issue proof and the main-vs-branch regression run and did not rerun them. The Done-when holds per the verifier's raw files. `../r3-verifier/repro-branch.txt` shows:
  - A1: the header row is pressed at clientY 354 (scrollNoWheel 0).
  - A2: the footer row is pressed at 729 of 1459.
  - A3: the backdrop link is refused `covered by div` with 0 wheels and 0 mousedowns.

  The regression run is in `../r3-verifier/repro-main.txt`.

### Nits

1. The cover logic takes three functions to read (RV1, readability). Behaviour is correct and tested; this is reader load only.
   - `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, and one five-clause parenthetical docstring describes it.
   - `around` is threaded down the recursion only to be carried back up and unpacked in `_wheel_toward`.
   - `_wheel_toward`, a motion helper, now also makes the refuse decision: the landing hit test returns False. `click_node` reads `not await top._wheel_toward(...)` as 'refuse'.
   - A reader must open three functions to answer 'when is a covered click refused without input?'.
   - Location: `abx/abx/page.py:689-708` (`hit_cover`), 656-657 and 726-744 (`_wheel_toward`).
   - Fix: make the cover a NamedTuple `(frame, hit, around)` with one line per field. Split the `hit_cover` docstring into 'returns (reason, cover)' plus 'cover is None when ...'. Optionally, return the area's middle from a small helper so the landing check sits in `click_node` next to the other refusals.

2. The pointer may park on a page sticky header that opens a hover menu (RV2, correctness). This is an assumption and is unreproduced.
   - For a cover in a frame around the element's (a page sticky header over an iframe), the pointer is parked on the click point under the cover, which is the header itself.
   - Real sticky headers often open a hover menu. That menu can then cover the element after the wheel and turn a clickable target into a `covered by ...` refusal.
   - The post-move re-check means nothing wrong is pressed.
   - Location: `abx/abx/page.py:745` (`at if around`).
   - Fix: the coder reproduces first with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box. Any page-document point gets the wheel without chaining.

3. The PR Scope line understates a change to the refusal wording (RV3, docs). I inferred this from the code, and no test pins either wording.
   - The case is an element in an in-process frame covered by a node of an outer frame. Its refusal used to read `covered (by something outside its frame)`.
   - The refusal now carries the outer frame's judgement. For a page backdrop over the frame, that is for example `covered by div`, or a named dialog with an outer-frame close ref.
   - `DECISIONS.md` records 'named by that frame'. The PR Scope line says 'the cover wording (#2) are unchanged'.
   - Location: the Scope section of the PR body, and `abx/abx/page.py:699-701`.
   - Fix: add one clause to the PR Scope: 'a cover from a frame around the element's is now named by that frame'.
