**Code review, round 1: PR #243 (#174) at `c63cf64`**

No blocking or should-fix findings. There are three nits, listed below, and no new issues.

## What the change does

It is a small, correct extension of `click_node`. A covered in-viewport point is now wheeled toward its scroller's middle, except in three cases:

- the cover spans the viewport (D9);
- the middle row hits the same node;
- the last wheel left the point under the same cover.

A cover from a frame around the element's is judged in that frame.

I traced seven paths against the code and the tests: backdrop, mid-screen dialog, moving overlay, page end, pane under page header, frame under page header, and frame under its own bar. Each is covered by a behaviour test that observes wheel/press events and scroll, not internals.

No CDP method was added (`cdp-methods.txt`). The docs (`SKILL.md`, `DESIGN-abx.md`, `TELLS.md` C11/D9, `DECISIONS.md`) match the behaviour.

## Checks

**Run by me**

- **Unit suite at `c63cf64`:** `cd abx && uv run pytest -q` gave 623 passed, exit 0, `test_allowlist` included (`unit.txt`).
- **Tests untouched:** `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` shows 0 removed or changed lines and 366 added across 5 test commits. There is no merge of `origin/main` on the branch (`tests-untouched.txt`).

**Not rerun by me; I relied on the r3-verifier's files**

- **Integration `t_abx.py`:** the verifier ran it at `cdd03bf` with 133 PASS, 0 FAIL. The 3 sticky checks and the probe "no scroll without wheel" pass (`../r3-verifier/integration.txt`). `git diff --stat cdd03bf HEAD` outside `evidence/` is empty, so the code is the same.
- **Issue proof** (`../r3-verifier/repro-branch.txt`), which matches the Done-when:
  - A1: header row pressed at clientY 354 (scrollNoWheel 0).
  - A2: footer row pressed at 729 of 1459.
  - A3: backdrop link refused `covered by div` with 0 wheels and 0 mousedowns.
- **Main-vs-branch regression:** in `../r3-verifier/repro-main.txt`.

## Nits

**RV1: reader load in `hit_cover` / `_wheel_toward`** (`abx/abx/page.py:689-708`, `656-657`, `726-744`)

Behaviour is correct and tested; this is readability only. A reader must open three functions to answer "when is a covered click refused without input?":

- `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, described by one five-clause parenthetical docstring.
- `around` is threaded down the recursion only to be carried back up and unpacked in `_wheel_toward`.
- `_wheel_toward`, a motion helper, now also makes the refuse decision, and `click_node` reads `not await top._wheel_toward(...)` as "refuse".

Fix: make the cover a NamedTuple `(frame, hit, around)` with one line per field, and split the docstring into "returns (reason, cover)" plus "cover is None when ...". Optionally, return the area's middle from a small helper so the landing check sits in `click_node` next to the other refusals.

**RV2: pointer parked on an outer-frame header** (`abx/abx/page.py:745`, `at if around`)

This is an assumption and was not reproduced. When the cover is in a frame around the element's (a page sticky header over an iframe), the pointer is parked on the click point under the cover, which is the header itself. Real sticky headers often open a hover menu. That menu could then cover the element after the wheel and turn a clickable target into a `covered by ...` refusal. The post-move re-check means nothing wrong is pressed.

Fix: the coder reproduces first with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box instead of on the cover; any page-document point gets the wheel without chaining.

**RV3: PR Scope understates a wording change** (PR #243 body, Scope; `abx/abx/page.py:699-701`)

This is inferred from code; no test pins either wording. The Scope line says "the cover wording (#2) are unchanged", but one refusal message did change. For an element in an in-process frame covered by a node of an outer frame:

- Before: `covered (by something outside its frame)`.
- Now: the outer frame's judgement, e.g. `covered by div`, or a named dialog with an outer-frame close ref, for a page backdrop over the frame.

`DECISIONS.md` already records "named by that frame".

Fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".
