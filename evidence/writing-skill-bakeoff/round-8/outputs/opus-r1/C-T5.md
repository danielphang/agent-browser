## Code review, round 1: no blocking findings

The review found no blocking or should-fix findings, three nits, and no new issues. It covers PR #243 for issue #174 at commit c63cf64. That code is identical to cdd03bf, which the verifier checked in round 3 (r3-verifier). The issue's Done-when holds, per the r3-verifier raw files.

### What the change does

The change is a small, correct extension of `click_node`. When a point inside the viewport is covered, `click_node` wheels it toward the middle of its scroller unless one of these holds:

- The cover spans the viewport (D9).
- The middle row hits the same node.
- The last wheel left the point under the same cover.

Frames around the element are judged in their own frame.

### What the reviewer checked

The reviewer traced these paths against the code and the tests: backdrop, mid-screen dialog, moving overlay, page end, pane under page header, frame under page header, and frame under its own bar. A behaviour test covers each path. The tests observe wheel and press events and scroll. They do not inspect internals.

- The full unit suite passes at c63cf64. `cd abx && uv run pytest -q` gives 623 passed, exit 0, with test_allowlist included (unit.txt).
- The test diff only adds lines. `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` shows 0 removed or changed lines and 366 added lines across 5 test commits. The branch has no merge of origin/main, so no ruling is needed (tests-untouched.txt).
- The change adds no CDP method (cdp-methods.txt).
- The docs match the behaviour: SKILL.md, DESIGN-abx.md, TELLS.md (C11, D9) and DECISIONS.md.

### What the reviewer read without rerunning

The verifier owns the lane-A integration run, and only one runs at a time, so the reviewer did not run `t_abx.py`. The verifier's run at cdd03bf gave 133 PASS and 0 FAIL. The 3 sticky checks and the probe "no scroll without wheel" pass (`../r3-verifier/integration.txt`). `git diff --stat cdd03bf HEAD` outside `evidence/` is empty, so the code is the same.

The reviewer also read the issue proof in `../r3-verifier/repro-branch.txt` and did not rerun it:

- A1: the header row was pressed at clientY 354, with scrollNoWheel 0.
- A2: the footer row sat at 729 of 1459.
- A3: the backdrop link was refused with `covered by div`, with 0 wheels and 0 mousedowns.

These results match the Done-when. The main-vs-branch regression run is in `../r3-verifier/repro-main.txt`.

### Nits

1. **`hit_cover` and `_wheel_toward` are hard to follow (RV1, readability).** `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, and one five-clause parenthetical docstring describes it (`abx/abx/page.py:689-708`). The recursion threads `around` down only to carry it back up and unpack it in `_wheel_toward` (`page.py:742-744`: `frame, hit, around = cover` / `if await frame.hit_at(px, mid) == hit: return False`). `_wheel_toward` is a motion helper, and it now also makes the refuse decision: the landing hit test returns False. `click_node` reads `not await top._wheel_toward(...)` as "refuse" (`page.py:656`). To answer "when is a covered click refused without input?", a reader must open three functions. Behaviour is correct and tested, so the cost is reader load only.
   Suggested fix: make the cover a NamedTuple `(frame, hit, around)` with one line per field. Split the `hit_cover` docstring into "returns (reason, cover)" plus "cover is None when ...". Optionally, return the area's middle from a small helper so the landing check sits in `click_node` next to the other refusals.

2. **The pointer may rest on an outer-frame header (RV2, correctness, not reproduced).** When the cover sits in a frame around the element's frame, such as a page sticky header over an iframe, the pointer is parked on the click point under the cover. That point is on the header itself (`abx/abx/page.py:745`, `at if around`). Real sticky headers often open a hover menu. That menu can then cover the element after the wheel and turn a clickable target into a `covered by ...` refusal. This is an assumption. The re-check after the move means nothing wrong is pressed.
   Suggested fix: the coder reproduces it first with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box. Any page-document point gets the wheel without chaining.

3. **The PR Scope line understates a wording change (RV3, docs, inferred from code).** An element in an in-process frame, covered by a node of an outer frame, used to be refused with `covered (by something outside its frame)`. The refusal now carries the outer frame's judgement (`abx/abx/page.py:699-701`). For a page backdrop over the frame, that is `covered by div` or a named dialog with an outer-frame close ref. DECISIONS.md records "named by that frame". The PR Scope line says "the cover wording (#2) are unchanged". No test pins either wording.
   Suggested fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".
