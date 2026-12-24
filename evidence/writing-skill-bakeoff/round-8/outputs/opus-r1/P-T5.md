**Code review, round 1, of PR #243 (issue #174) at `c63cf64`: no blocking or should-fix findings, three nits. The code at `c63cf64` is identical to the verified `cdd03bf`.**

## What the change does

It extends `click_node`. When a point inside the viewport is covered, the pointer wheels it toward its scroller's middle. It refuses without input in three cases:

- the cover spans the viewport (D9);
- the middle row hits the same node;
- the last wheel left the point under the same cover.

Frames around the element are judged in their own frame.

I traced each path against the code and the tests:

- backdrop
- mid-screen dialog
- moving overlay
- page end
- pane under page header
- frame under page header
- frame under its own bar

Each path has a behaviour test that observes wheel and press events and scroll, not internals.

## Checks

- **Unit suite (pass):** `cd abx && uv run pytest -q` at `c63cf64` gave 623 passed, exit 0, including `test_allowlist` (`unit.txt`).
- **Tests untouched (pass):** `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` shows 0 removed or changed lines and 366 added across 5 test commits. The branch has no merge of `origin/main`, so no ruling is needed (`tests-untouched.txt`).
- **No CDP method added** (`cdp-methods.txt`).
- **Integration `t_abx.py` (not run by me):** the lane-A run belongs to the verifier, one run at a time. The r3 verifier ran it at `cdd03bf` with 133 PASS and 0 FAIL. The 3 sticky checks and the probe "no scroll without wheel" passed (`../r3-verifier/integration.txt`). `git diff --stat cdd03bf HEAD` outside `evidence/` is empty, so the result applies to this code.
- **Issue proof and main-vs-branch regression (read, not rerun):** `../r3-verifier/repro-branch.txt` matches the Done-when:
  - A1: the header row was pressed at clientY 354, with scrollNoWheel 0.
  - A2: the footer row was pressed at 729 of 1459.
  - A3: the backdrop link was refused with `covered by div`, with 0 wheels and 0 mousedowns.

  The regression on main is in `../r3-verifier/repro-main.txt`.
- **Docs:** the `SKILL.md`, `DESIGN-abx.md`, `TELLS.md` (C11/D9) and `DECISIONS.md` changes match the behaviour.

## Nits

**RV1: `hit_cover` and `_wheel_toward` are hard to follow (readability)**

Location: `abx/abx/page.py:689-708`, `656-657`, `726-744`.

`hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, and its docstring describes this in one five-clause parenthetical. `around` is passed down the recursion only so that `_wheel_toward` can unpack it on the way back up. `_wheel_toward` is a motion helper, but it now also makes the refuse decision: the landing hit test returns False, and `click_node` treats `not await top._wheel_toward(...)` as "refuse". To answer "when is a covered click refused without input?", a reader has to open three functions. The behaviour is correct and tested.

Suggested fix:

- Make the cover a NamedTuple `(frame, hit, around)` with one line per field.
- Split the `hit_cover` docstring into "returns (reason, cover)" and "cover is None when ...".
- Optionally, have a small helper return the area's middle, so the landing check sits in `click_node` next to the other refusals.

**RV2: the pointer is parked on an outer-frame header (correctness, not reproduced)**

Location: `abx/abx/page.py:745` (`at if around`).

Consider a cover in a frame around the element's frame, such as a page sticky header over an iframe. Here the pointer is parked on the click point under the cover, which is on the header itself. Real sticky headers often open a hover menu. That menu could cover the element after the wheel and turn a clickable target into a `covered by ...` refusal. This is an assumption. Because of the re-check after the move, nothing wrong gets pressed.

Suggested fix: first reproduce it with a hover-menu header over an iframe. If the problem appears, park the pointer on a page point outside the frame box. Any point in the page document receives the wheel without chaining.

**RV3: the PR Scope line understates a wording change (docs)**

Location: PR #243 body, Scope ("the cover wording (#2) are unchanged"); `abx/abx/page.py:699-701`.

Take an element in an in-process frame that is covered by a node of an outer frame. Its refusal used to read `covered (by something outside its frame)`. It now carries the outer frame's judgement. For a page backdrop over the frame, that can be `covered by div` or a named dialog with an outer-frame close ref. `DECISIONS.md` records "named by that frame", but the PR Scope line says the wording is unchanged. I inferred this from the code; no test pins either wording.

Suggested fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".

No new issues were filed.
