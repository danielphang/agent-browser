## Code review r1: no blocking findings, three nits

The review found no blocking or should-fix findings in PR #243 (issue #174). It found three nits, listed below. I reviewed commit c63cf64. Its code is identical to cdd03bf, the commit the r3 verifier checked.

### What the change does

The change is a small, correct extension of `click_node`. When a cover hides a click point inside the viewport, `click_node` wheels the point toward its scroller's middle. It skips the wheel in three cases:

- The cover spans the viewport (D9).
- The middle row hits the same node.
- The last wheel left the point under the same cover.

Frames around the element are judged in their frame.

I traced these paths against the code and the tests:

- backdrop
- mid-screen dialog
- moving overlay
- page end
- pane under a page header
- frame under a page header
- frame under its own bar

A behaviour test covers each path. Each test observes wheel and press events and scroll.

The docs match the behaviour: `SKILL.md`, `DESIGN-abx.md`, `TELLS.md` C11/D9 and `DECISIONS.md`.

### Checks

- The full unit suite passes at c63cf64. `cd abx && uv run pytest -q` reports 623 passed, exit 0, with `test_allowlist` included (`unit.txt`).
- The branch leaves existing tests untouched. `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` shows 0 removed or changed lines and 366 added lines across 5 test commits. The branch has no merge of `origin/main`, so no ruling is needed (`tests-untouched.txt`).
- The change adds no CDP method (`cdp-methods.txt`).
- I did not run the integration suite `t_abx.py`. The verifier owns the lane-A run, and lane-A runs one at a time. The r3 verifier ran it at cdd03bf: 133 PASS, 0 FAIL, with the 3 sticky checks and the probe "no scroll without wheel" passing (`../r3-verifier/integration.txt`). `git diff --stat cdd03bf HEAD` outside `evidence/` is empty, so the code is the same.
- I read the issue proof and the main-versus-branch regression run, and did not rerun them. The branch run (`../r3-verifier/repro-branch.txt`) matches the Done-when:
  - A1: the header row was pressed at clientY 354, with scrollNoWheel 0.
  - A2: the footer row was pressed at 729 of 1459.
  - A3: the backdrop link was refused with `covered by div`, with 0 wheels and 0 mousedowns.

  The regression run is in `../r3-verifier/repro-main.txt`.

The Done-when holds per the r3 verifier's raw files.

### Nit: `hit_cover` and `_wheel_toward` are hard to follow (RV1, readability)

Location: `abx/abx/page.py:689-708` (`hit_cover`), `656-657` and `726-744` (`_wheel_toward`).

`hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`. One docstring with a five-clause parenthetical describes it. `around` travels down the recursion only to be carried back up and unpacked in `_wheel_toward`.

`_wheel_toward` is a motion helper. It now also decides to refuse: it returns False when the landing hit test hits the cover. `click_node` reads `not await top._wheel_toward(...)` as "refuse". To answer "when is a covered click refused without input?", a reader must open three functions.

Evidence: `page.py:656` `if not cover or cover == held or not await top._wheel_toward(`; `page.py:742-744` `frame, hit, around = cover` / `if await frame.hit_at(px, mid) == hit: return False`.

The behaviour is correct and tested. This nit concerns reader load only. I reproduced it.

Suggested fix: make the cover a NamedTuple `(frame, hit, around)` with one line per field. Split the `hit_cover` docstring into "returns (reason, cover)" and "cover is None when ...". Optionally, return the area's middle from a small helper, so the landing check sits in `click_node` next to the other refusals.

### Nit: the pointer may park on a hover-menu header (RV2, correctness)

Location: `abx/abx/page.py:745` (`at if around`).

A cover can sit in a frame around the element's frame, such as a page sticky header over an iframe. In that case the pointer is parked on the click point under the cover, which is on the header itself. Real sticky headers often open a hover menu. That menu can then cover the element after the wheel, and turn a clickable target into a `covered by ...` refusal.

Evidence: `page.py:745` `await self.move_to(*(at if around else human.click_point((area[0], mid, area[2], 0), self.rng)), area[2])`.

This is an assumption, and it is unreproduced. The re-check after the move means nothing wrong is pressed.

Suggested fix: the coder reproduces it first with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box. Any page-document point gets the wheel without chaining.

### Nit: the PR Scope line understates a wording change (RV3, docs)

Location: PR #243 body, Scope ("the cover wording (#2) are unchanged"); `abx/abx/page.py:699-701`.

Take an element in an in-process frame, covered by a node of an outer frame. Its refusal used to read `covered (by something outside its frame)`. It now carries the outer frame's judgement. For a page backdrop over the frame, that is, for example, `covered by div`, or a named dialog with an outer-frame close ref. `DECISIONS.md` records "named by that frame", while the PR Scope line says the wording is unchanged.

Evidence: `page.py:699-701` `reason, cover = await f.parent.hit_cover(f.owner, x, y, around=True) ...` / `return reason or ("covered by iframe" ... else "covered (by something outside its frame)"), cover`.

I inferred this from the code and did not reproduce it. No test pins either wording.

Suggested fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".

### New issues

No new issues.
