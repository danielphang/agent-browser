**Review round 1 of PR #243 (issue #174): no blocking or should-fix findings.** Three nits are listed below. No new issues were opened.

I reviewed commit `c63cf64`. Its code is identical to `cdd03bf`, the commit the verifier ran: `git diff --stat cdd03bf HEAD` outside `evidence/` is empty.

## What the change does

The change is a small, correct extension of `click_node`. When the click point is in the viewport but covered, the click now wheels the point toward the middle of its scroller. It refuses without wheeling in three cases:

- the cover spans the viewport (D9)
- the middle row hits the same node
- the last wheel left the point under the same cover

Frames around the element are judged in their own frame.

I traced seven paths against the code and the tests: backdrop, mid-screen dialog, moving overlay, page end, pane under a page header, frame under a page header, and frame under its own bar. Each has a behaviour test that observes wheel and press events and scroll, with no reliance on internals.

## What I ran

- **Unit suite:** `cd abx && uv run pytest -q` gave 623 passed, exit 0, with `test_allowlist` included (`unit.txt`).
- **Tests untouched:** `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` shows 0 removed or changed lines and 366 added lines across 5 test commits. The branch has no merge of `origin/main` (`tests-untouched.txt`).
- **CDP methods:** none added (`cdp-methods.txt`).
- **Docs:** `skills/browser/SKILL.md`, `DESIGN-abx.md`, `TELLS.md` (C11/D9) and `DECISIONS.md` match the behaviour.

## What I read but did not run

- **Integration `t_abx.py`:** the verifier owns this run. At `cdd03bf` it recorded 133 PASS and 0 FAIL. The 3 sticky checks and the probe "no scroll without wheel" pass (`../r3-verifier/integration.txt`).
- **Issue proof:** `../r3-verifier/repro-branch.txt` matches the Done-when.
  - A1: the header row was pressed at clientY 354, with scrollNoWheel 0.
  - A2: the footer row was pressed at 729 of 1459.
  - A3: the backdrop link was refused with `covered by div`, with 0 wheels and 0 mousedowns.
- **Main-vs-branch regression run:** recorded in `../r3-verifier/repro-main.txt`.

## Nits

**RV1, readability: the refusal decision is spread over three functions.** Location: `abx/abx/page.py:689-708` (`hit_cover`), `656-657` and `726-744` (`_wheel_toward`).

- `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, described by a single five-clause parenthetical docstring.
- `around` is threaded down the recursion only to be carried back up and unpacked in `_wheel_toward`.
- `_wheel_toward` is a motion helper, but it now also makes the refuse decision, and `click_node` reads `not await top._wheel_toward(...)` as "refuse".

A reader must open three functions to answer "when is a covered click refused without input?" Behaviour is correct and tested.

Suggested fix: make the cover a NamedTuple `(frame, hit, around)` with one line per field. Split the `hit_cover` docstring into "returns (reason, cover)" plus "cover is None when ...". Optionally, return the area's middle from a small helper so the landing check sits in `click_node` next to the other refusals.

**RV2, correctness, not reproduced: the pointer is parked on an outer-frame header.** Location: `abx/abx/page.py:745` (`at if around`).

When the cover is in a frame around the element's frame, such as a page sticky header over an iframe, the pointer is parked on the click point under the cover. That point is on the header itself. Real sticky headers often open a hover menu. That menu could cover the element after the wheel and turn a clickable target into a `covered by ...` refusal.

This is an assumption. The re-check after the move means nothing wrong is pressed.

Suggested fix: the coder reproduces first with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box. Any page-document point gets the wheel without chaining.

**RV3, docs: the PR Scope line understates a wording change.** Location: PR #243 body, Scope ("the cover wording (#2) are unchanged"); `abx/abx/page.py:699-701`.

A refusal for an element in an in-process frame covered by a node of an outer frame used to read `covered (by something outside its frame)`. It now carries the outer frame's judgement. For a page backdrop over the frame, that is `covered by div`, or a named dialog with an outer-frame close ref.

`DECISIONS.md` records "named by that frame", but the PR Scope line says the wording is unchanged. I inferred this from the code, and no test pins either wording.

Suggested fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".
