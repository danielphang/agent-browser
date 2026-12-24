## Code review r1 for PR #243 (#174)

The review found no blocking or should-fix findings. Three nits remain, and the review raised no new issues. The reviewed commit is c63cf64. Its code matches the verified commit cdd03bf: `git diff --stat cdd03bf HEAD` outside `evidence/` is empty.

### What the change does

The change is a small, correct extension of `click_node`. When a cover hides an in-viewport point, `click_node` wheels the point toward its scroller's middle. It skips the wheel in three cases:

- The cover spans the viewport (D9).
- The middle row hits the same node.
- The last wheel left the point under the same cover.

Frames around the element are judged in their own frame.

I traced these paths against the code and the tests:

- backdrop
- mid-screen dialog
- moving overlay
- page end
- pane under a page header
- frame under a page header
- frame under its own bar

A behaviour test covers each path. The tests observe wheel and press events and scroll. None of them inspect internals.

### Checks

- The full unit suite passes at c63cf64. `cd abx && uv run pytest -q` gives 623 passed, exit 0, with `test_allowlist` included (`unit.txt`).
- The branch leaves existing tests untouched. `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` shows 0 removed or changed lines and 366 added lines across 5 test commits. The branch has no merge of `origin/main`, so no ruling is needed (`tests-untouched.txt`).
- The change adds no CDP method (`cdp-methods.txt`).
- The docs match the behaviour: `SKILL.md`, `DESIGN-abx.md`, `TELLS.md` (C11, D9) and `DECISIONS.md`.
- I did not run the integration suite (`t_abx.py`). The verifier owns the lane-A run, and only one run happens at a time. The r3 verifier ran it at cdd03bf and got 133 PASS, 0 FAIL. The 3 sticky checks and the probe "no scroll without wheel" pass (`../r3-verifier/integration.txt`).
- I read the issue proof and the main-vs-branch regression run and did not rerun them. `../r3-verifier/repro-branch.txt` shows the Done-when holds:
  - A1: the header row is pressed at clientY 354 (scrollNoWheel 0).
  - A2: the footer row is pressed at 729 of 1459.
  - A3: the backdrop link is refused with `covered by div`, with 0 wheels and 0 mousedowns.

  The regression is in `../r3-verifier/repro-main.txt`.

### Nits

**Reader load in `hit_cover` and `_wheel_toward` (RV1, readability)**

Location: `abx/abx/page.py:689-708` (`hit_cover`), plus lines 656-657 and 726-744 (`_wheel_toward`).

- `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`. One five-clause parenthetical docstring describes this return value.
- `around` travels down the recursion, then travels back up so `_wheel_toward` can unpack it.
- `_wheel_toward` is a motion helper, and it now also decides refusal: the landing hit test returns False. `click_node` reads `not await top._wheel_toward(...)` as "refuse".
- To answer "when is a covered click refused without input?", a reader must open three functions.

Evidence: `page.py:656` `if not cover or cover == held or not await top._wheel_toward(`, and `page.py:742-744` `frame, hit, around = cover` / `if await frame.hit_at(px, mid) == hit: return False`.

The behaviour is correct and tested. This nit concerns reader load only, and it is reproduced.

Suggested fix:

1. Make the cover a NamedTuple `(frame, hit, around)` with one line per field.
2. Split the `hit_cover` docstring into "returns (reason, cover)" and "cover is None when ...".
3. Optionally, return the area's middle from a small helper. The landing check can then sit in `click_node` next to the other refusals.

**Pointer parked on an outer-frame header (RV2, correctness)**

Location: `abx/abx/page.py:745` (`at if around`).

The cover can sit in a frame around the element's frame, such as a page sticky header over an iframe. In that case the pointer is parked on the click point under the cover, which is on the header itself. Real sticky headers often open a hover menu. After the wheel, that menu can cover the element and turn a clickable target into a `covered by ...` refusal.

Evidence: `page.py:745` `await self.move_to(*(at if around else human.click_point((area[0], mid, area[2], 0), self.rng)), area[2])`.

This finding is an assumption and is not reproduced. The post-move re-check means nothing wrong is pressed.

Suggested fix: the coder first reproduces this with a hover-menu header over an iframe. If the problem appears, park the pointer on a page point outside the frame box. Any page-document point gets the wheel without chaining.

**PR Scope line understates a wording change (RV3, docs)**

Location: the Scope section of the PR #243 body ("the cover wording (#2) are unchanged"), and `abx/abx/page.py:699-701`.

The wording changed for one refusal case: an element in an in-process frame, covered by a node of an outer frame.

- Old wording: `covered (by something outside its frame)`.
- New wording: the outer frame's judgement. Examples are `covered by div`, or, for a page backdrop over the frame, a named dialog with an outer-frame close ref.

`DECISIONS.md` records "named by that frame". The PR Scope line says the wording is unchanged.

Evidence: `page.py:699-701` `reason, cover = await f.parent.hit_cover(f.owner, x, y, around=True) ...` / `return reason or ("covered by iframe" ... else "covered (by something outside its frame)"), cover`.

This finding is inferred from the code and not reproduced. No test pins either wording.

Suggested fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".
