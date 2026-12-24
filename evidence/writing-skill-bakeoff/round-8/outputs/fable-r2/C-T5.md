## Code review, round 1: no blocking or should-fix findings

This review found three nits and no new issues. I reviewed the sticky-bar click fix (PR #243, issue #174) at `c63cf64`. The code is the same as at `cdd03bf`, which the verifier checked: `git diff --stat cdd03bf HEAD` outside `evidence/` is empty.

### What the change does

The change is a small, correct extension of `click_node`. A covered in-viewport point is wheeled toward its scroller's middle, with three exceptions:

- the cover spans the viewport (D9)
- the middle row hits the same node
- the last wheel left the point under the same cover

Frames around the element are judged in their frame.

I traced seven paths against the code and the tests: backdrop, mid-screen dialog, moving overlay, page end, pane under page header, frame under page header, and frame under own bar. A behaviour test covers each path. These tests observe wheel/press events and scroll, and they do not observe internals.

### Checks

- The full unit suite passes at `c63cf64`: `cd abx && uv run pytest -q` gives 623 passed, exit 0, with `test_allowlist` included (`unit.txt`).
- The branch only adds test lines. `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` shows 0 removed or changed lines and 366 added across 5 test commits (`tests-untouched.txt`). The branch has no merge of `origin/main`, so no ruling is needed.
- No CDP method is added (`cdp-methods.txt`).
- The docs match the behaviour: `SKILL.md`, `DESIGN-abx.md`, `TELLS.md` C11/D9 and `DECISIONS.md`.

I did not run two checks myself.

- I did not run the integration suite `t_abx.py`. The verifier owns the lane-A run, and only one runs at a time. The verifier's round 3 run at `cdd03bf` gave 133 PASS and 0 FAIL. The 3 sticky checks and the probe "no scroll without wheel" pass (`../r3-verifier/integration.txt`).
- I read the issue proof and the main-vs-branch regression run and did not rerun them. The proof in `../r3-verifier/repro-branch.txt` matches the Done-when:
  - A1: the header row is pressed at clientY 354, with scrollNoWheel 0.
  - A2: the footer row is pressed at 729 of 1459.
  - A3: the backdrop link is refused with `covered by div`, with 0 wheels and 0 mousedowns.

  The regression run is in `../r3-verifier/repro-main.txt`.

### Nits

1. The refusal logic for a covered click is spread over three functions (RV1, readability, reproduced). Behaviour is correct and tested, so this costs only reader effort. A reader must open all three functions to answer "when is a covered click refused without input?"
   - `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, and one five-clause parenthetical docstring describes it.
   - `around` is threaded down the recursion only to be carried back up and unpacked in `_wheel_toward`.
   - `_wheel_toward` is a motion helper, and it now also decides to refuse: the landing hit test returns `False`. `click_node` reads `not await top._wheel_toward(...)` as "refuse".

   Location: `abx/abx/page.py:689-708`, `656-657` and `726-744`.

   Fix: make the cover a `NamedTuple` `(frame, hit, around)` with one line per field. Split the `hit_cover` docstring into "returns (reason, cover)" plus "cover is None when ...". Optionally, return the area's middle from a small helper so the landing check sits in `click_node` next to the other refusals.

2. The pointer may be parked on a sticky header that opens a hover menu (RV2, correctness, not reproduced). This is an assumption. When the cover is in a frame around the element's frame, such as a page sticky header over an iframe, the pointer is parked on the click point under the cover. That point is on the header itself. Real sticky headers often open a hover menu. That menu can then cover the element after the wheel and turn a clickable target into a `covered by ...` refusal. The post-move re-check means nothing wrong is pressed.

   Location: `abx/abx/page.py:745` (`at if around`).

   Fix: the coder first reproduces it with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box. Any page-document point gets the wheel without chaining.

3. The PR Scope line says the cover wording is unchanged, and one refusal wording did change (RV3, docs, not reproduced). I inferred this from the code, and no test pins either wording. The case is an element in an in-process frame covered by a node of an outer frame. Its refusal used to read `covered (by something outside its frame)`. It now carries the outer frame's judgement. For a page backdrop over the frame, that is `covered by div`, or a named dialog with an outer-frame close ref. `DECISIONS.md` records "named by that frame". The Scope line in the PR body says "the cover wording (#2) are unchanged".

   Location: PR body, Scope; `abx/abx/page.py:699-701`.

   Fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".
