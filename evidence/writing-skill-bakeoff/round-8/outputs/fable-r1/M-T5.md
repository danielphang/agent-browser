## Code review, round 1: no blocking or should-fix findings

The sticky-bar click change (PR #243, for issue #174) is a small, correct extension of `click_node`. I found three nits and no new issues. The Done-when holds per the round 3 verifier's raw files.

I reviewed commit `c63cf64`. Its code is the same as the commit the verifier ran (`cdd03bf`): `git diff --stat cdd03bf HEAD` outside `evidence/` is empty.

### What the change does

A covered in-viewport point is wheeled toward its scroller's middle. Three cases stop the wheel:

- the cover spans the viewport (D9)
- the middle row hits the same node
- the last wheel left the point under the same cover

Frames around the element are judged in their frame.

I traced seven paths against the code and the tests: backdrop, mid-screen dialog, moving overlay, page end, pane under page header, frame under page header, and frame under its own bar. A behaviour test covers each path by observing wheel and press events and scroll.

The docs match the behaviour: `SKILL.md`, `DESIGN-abx.md`, `TELLS.md` (C11, D9) and `DECISIONS.md`.

### Checks

| Check | Result | Evidence |
|---|---|---|
| Full unit suite at `c63cf64`: `cd abx && uv run pytest -q` | Pass: 623 passed, exit 0, `test_allowlist` included | `unit.txt` |
| Existing tests untouched: `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` | Pass: 0 removed or changed lines, 366 added across 5 test commits. The branch has no merge of `origin/main`. No ruling needed. | `tests-untouched.txt` |
| No CDP method added | Pass | `cdp-methods.txt` |
| Integration run of `t_abx.py` | Not exercised by me. The verifier owns the lane-A run, one at a time. The verifier ran it at `cdd03bf`: 133 PASS, 0 FAIL. The 3 sticky checks and the probe 'no scroll without wheel' pass. | `../r3-verifier/integration.txt` |
| Issue proof and main-vs-branch regression run | Not exercised by me. I read the verifier's files and did not rerun them. | `../r3-verifier/repro-branch.txt`, `../r3-verifier/repro-main.txt` |

The issue proof in `repro-branch.txt` matches the Done-when:

- A1: the header row is pressed at clientY 354 (scrollNoWheel 0).
- A2: the footer row is pressed at 729 of 1459.
- A3: the backdrop link is refused with `covered by div`, with 0 wheels and 0 mousedowns.

### Nits

1. **The cover logic takes three functions to follow** (RV1, readability, `abx/abx/page.py:689-708`, `656-657` and `726-744`). Behaviour is correct and tested. The only cost is reader load, and I confirmed it in the code.
   - `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`. One five-clause parenthetical docstring describes it.
   - `around` is threaded down the recursion only to be carried back up and unpacked in `_wheel_toward`.
   - `_wheel_toward` is a motion helper, and it now also makes the refuse decision: the landing hit test returns False. `click_node` reads `not await top._wheel_toward(...)` as "refuse".
   - A reader must open three functions to answer "when is a covered click refused without input?".
   - Evidence: `page.py:656` has `if not cover or cover == held or not await top._wheel_toward(`. `page.py:742-744` has `frame, hit, around = cover` and `if await frame.hit_at(px, mid) == hit: return False`.
   - Fix: make the cover a NamedTuple `(frame, hit, around)` with one line per field. Split the `hit_cover` docstring into "returns (reason, cover)" plus "cover is None when ...". Optionally, return the area's middle from a small helper so the landing check sits in `click_node` next to the other refusals.

2. **The pointer may park on a page header that opens a hover menu** (RV2, correctness, `abx/abx/page.py:745`, `at if around`). This is an assumption and I did not reproduce it.
   - When the cover is in a frame around the element's frame (a page sticky header over an iframe), the pointer is parked on the click point under the cover. That point is on the header itself.
   - Real sticky headers often open a hover menu. That menu can then cover the element after the wheel and turn a clickable target into a `covered by ...` refusal.
   - The post-move re-check means nothing wrong is pressed.
   - Evidence: `page.py:745` has `await self.move_to(*(at if around else human.click_point((area[0], mid, area[2], 0), self.rng)), area[2])`.
   - Fix: the coder reproduces first with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box. Any page-document point gets the wheel without chaining.

3. **The PR Scope line understates a change to one refusal message** (RV3, docs, PR #243 body and `abx/abx/page.py:699-701`). I inferred this from the code, and no test pins either wording.
   - The case is an element in an in-process frame, covered by a node of an outer frame. The refusal used to read `covered (by something outside its frame)`.
   - The refusal now carries the outer frame's judgement. For a page backdrop over the frame, that is e.g. `covered by div`, or a named dialog with an outer-frame close ref.
   - `DECISIONS.md` records "named by that frame". The PR Scope line says "the cover wording (#2) are unchanged".
   - Evidence: `page.py:699-701` has `reason, cover = await f.parent.hit_cover(f.owner, x, y, around=True) ...` and `return reason or ("covered by iframe" ... else "covered (by something outside its frame)"), cover`.
   - Fix: add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".

### What I read

- Issue #174, which has no comments.
- PR #243, and `git diff origin/main...HEAD` for every non-evidence file.
- `abx/abx/page.py:96-138`, `558-580` and `611-752` at `c63cf64`.
- `abx/abx/human.py:61-63`.
- All of `abx/tests/test_sticky_click.py`, and `abx/tests/test_cover.py:320-356`.
- `check_sticky` and `ALL_CHECKS` 131-133 in `stealth-check/t_abx.py`, and `stealth-check/www/sticky.html`.
- The diffs of `DECISIONS.md`, `DESIGN-abx.md`, `TELLS.md` and `skills/browser/SKILL.md`.
- The round 3 verifier's `verdict.json`, `gate.txt`, `screen-state.txt`, `integration.txt`, `unit.txt` and `repro-branch.txt` (A1-B2).
- The workflow skill, role and verdict-schema references.
