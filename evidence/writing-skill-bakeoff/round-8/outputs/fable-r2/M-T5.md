## Code review, round 1: no blocking or should-fix findings, three nits

I reviewed the sticky-bar click fix (PR #243, for issue #174) at the branch head (`c63cf64`) and found nothing that blocks the merge. The three findings are all nits, and I raise no new issues. The code I reviewed is the same code the verifier checked (`cdd03bf`): `git diff --stat cdd03bf HEAD` outside `evidence/` is empty.

### What the change does

The change is a small, correct extension of `click_node`. A covered point inside the viewport is wheeled toward the middle of its scroller, with three exceptions:

- the cover spans the viewport (D9);
- the middle row hits the same node;
- the last wheel left the point under the same cover.

Frames around the element are judged in their own frame.

I traced seven paths against the code and the tests: backdrop, mid-screen dialog, moving overlay, page end, pane under a page header, frame under a page header, and frame under its own bar. Each path has a behaviour test that observes wheel and press events and scroll. No test of these paths inspects internals.

The docs match the behaviour: `skills/browser/SKILL.md`, `DESIGN-abx.md`, `TELLS.md` (C11, D9) and `DECISIONS.md`. The change adds no CDP method (`cdp-methods.txt`). The Done-when holds, according to the verifier's raw files (r3-verifier).

### Checks

| Check | Result | Evidence |
| --- | --- | --- |
| Full unit suite at `c63cf64`: `cd abx && uv run pytest -q` | Pass: 623 passed, exit 0, `test_allowlist` included | `unit.txt` |
| Tests untouched: `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` | Pass: 0 removed or changed lines, 366 added across 5 test commits. The branch has no merge of `origin/main`, so no ruling is needed. | `tests-untouched.txt` |
| Integration run of `t_abx.py` | Not exercised by me | `../r3-verifier/integration.txt` |
| Issue proof and main-vs-branch regression run | Not exercised by me: read, did not rerun | `../r3-verifier/repro-branch.txt`, `../r3-verifier/repro-main.txt` |

I did not run the integration suite. The verifier owns the lane-A run, and only one runs at a time. The verifier ran it at `cdd03bf` with 133 PASS and 0 FAIL. The 3 sticky checks and the probe "no scroll without wheel" pass.

I read the issue proof in `repro-branch.txt`, and it matches the Done-when:

- A1: the header row is pressed at clientY 354 (scrollNoWheel 0).
- A2: the footer row is pressed at 729 of 1459.
- A3: the backdrop link is refused with `covered by div`, with 0 wheels and 0 mousedowns.

The regression run is in `repro-main.txt`.

### Nits

#### 1. `hit_cover` and `_wheel_toward` are hard to read (RV1, readability)

Location: `abx/abx/page.py:689-708` (`hit_cover`), `656-657` and `726-744` (`_wheel_toward`).

A reader must open three functions to answer "when is a covered click refused without input?" The behaviour is correct and tested, so this costs reader effort only. I confirmed it in the code.

- `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, and one five-clause parenthetical docstring describes it.
- `around` is threaded down the recursion only to be carried back up and unpacked in `_wheel_toward`.
- `_wheel_toward` is a motion helper, and it now also makes the refuse decision: the landing hit test returns `False`. `click_node` reads `not await top._wheel_toward(...)` as "refuse" (`page.py:656`, `page.py:742-744`).

Suggested fix: make the cover a `NamedTuple` (`frame`, `hit`, `around`) with one line per field. Split the `hit_cover` docstring into "returns (reason, cover)" plus "cover is None when ...". Optionally, return the area's middle from a small helper so the landing check sits in `click_node` next to the other refusals.

#### 2. The pointer may park on an outer-frame header (RV2, correctness, not reproduced)

Location: `abx/abx/page.py:745` (`at if around`).

When the cover is in a frame around the element's frame (a page sticky header over an iframe), the pointer parks on the click point under the cover. That point is on the header itself. Real sticky headers often open a hover menu. That menu can then cover the element after the wheel and turn a clickable target into a `covered by ...` refusal.

This is an assumption, and I did not reproduce it. The re-check after the move means nothing wrong is pressed.

Suggested fix: the coder reproduces it first with a hover-menu header over an iframe. If the problem appears, park the pointer off the cover, on a page point outside the frame box. Any page-document point gets the wheel without chaining.

#### 3. The PR Scope line understates a wording change (RV3, docs, not reproduced)

Location: PR #243 body, Scope ("the cover wording (#2) are unchanged"); `abx/abx/page.py:699-701`.

The refusal text changes for an element in an in-process frame that is covered by a node of an outer frame. It used to read `covered (by something outside its frame)`. It now carries the outer frame's judgement. For a page backdrop over the frame, that is `covered by div`, or a named dialog with an outer-frame close ref.

`DECISIONS.md` records "named by that frame", while the PR Scope line says the wording is unchanged. I inferred this from the code, and no test pins either wording.

Suggested fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".
