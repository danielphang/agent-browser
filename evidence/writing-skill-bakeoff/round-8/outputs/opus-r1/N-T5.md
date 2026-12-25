## Review r1: PR #243 (#174) at `c63cf64`

**Verdict: no blocking or should-fix findings. Three nits, none of which needs to hold the merge.**

The code at `c63cf64` is identical to the verified `cdd03bf` (`git diff --stat cdd03bf HEAD` outside `evidence/` is empty).

### What the change does

It is a small, correct extension of `click_node`. When an in-viewport point is covered, it is wheeled toward its scroller's middle, with three exceptions:

- the cover spans the viewport (D9),
- the middle row hits the same node, or
- the last wheel left the point under the same cover.

Frames around the element are judged in their own frame.

### What I checked

- **Paths traced against the code and the tests:**
  - backdrop
  - mid-screen dialog
  - moving overlay
  - page end
  - pane-under-page-header
  - frame-under-page-header
  - frame-under-own-bar

  Each path has a behaviour test that observes wheel/press events and scroll, not internals.
- **Unit suite:** `cd abx && uv run pytest -q` gives 623 passed, exit 0, `test_allowlist` included (`unit.txt`).
- **Tests untouched:** the test diff only adds lines. `git log -p --first-parent --no-merges ad0030e..HEAD -- abx/tests stealth-check/t_abx.py` shows 0 removed or changed lines and 366 added across 5 test commits. There is no merge of `origin/main` on the branch (`tests-untouched.txt`).
- **CDP methods:** no new CDP method is added (`cdp-methods.txt`).
- **Docs:** `SKILL.md`, `DESIGN-abx.md`, `TELLS.md` (C11/D9) and `DECISIONS.md` match the behaviour.

### What I read but did not rerun

The integration run and the issue proof belong to the verifier, so I read their raw files instead of rerunning them.

- **Integration (`t_abx.py`):** r3-verifier ran it at `cdd03bf`. Result: 133 PASS, 0 FAIL. The 3 sticky checks and the probe "no scroll without wheel" pass (`../r3-verifier/integration.txt`).
- **Issue proof (`../r3-verifier/repro-branch.txt`):** all three cases match the Done-when.
  - A1: header row pressed at clientY 354 (scrollNoWheel 0).
  - A2: footer row pressed at 729 of 1459.
  - A3: backdrop link refused with `covered by div`, with 0 wheels and 0 mousedowns.
- **Main-vs-branch regression:** in `../r3-verifier/repro-main.txt`.

### Nits

**RV1: reader load in `hit_cover` / `_wheel_toward`** (`abx/abx/page.py:689-708`, `656-657`, `726-744`)

The problem:

- `hit_cover` returns `(reason, (frame, (node, frame_id), around) | None)`, and one five-clause docstring describes it.
- `around` is passed down the recursion only to be carried back up and unpacked in `_wheel_toward`.
- `_wheel_toward` is a motion helper, but it now also makes the refuse decision.
- `click_node` reads `not await top._wheel_toward(...)` as "refuse".

To answer "when is a covered click refused without input?", a reader has to open three functions. Behaviour is correct and tested; this is reader load only.

*Suggested fix:*

- Make the cover a NamedTuple `(frame, hit, around)` with one line per field.
- Split the `hit_cover` docstring into "returns (reason, cover)" and "cover is None when …".
- Optionally, return the area's middle from a small helper, so the landing check sits in `click_node` next to the other refusals.

**RV2: pointer parked on an outer-frame header** (`abx/abx/page.py:745`, `at if around`; not reproduced)

Take a cover in a frame around the element's, such as a page sticky header over an iframe. There, the pointer is parked on the click point under the cover, which is on the header itself.

Real sticky headers often open a hover menu. That menu could then cover the element after the wheel and turn a clickable target into a `covered by ...` refusal. This is an assumption. The post-move re-check means nothing wrong is pressed.

*Suggested fix:* the coder first reproduces this with a hover-menu header over an iframe. If it bites, park the pointer on a page point outside the frame box instead of on the cover. Any page-document point gets the wheel without chaining.

**RV3: PR Scope line understates a wording change** (PR #243 body, Scope; `abx/abx/page.py:699-701`; inferred from code)

Consider an element in an in-process frame that is covered by a node of an outer frame.

- **Before:** the refusal read `covered (by something outside its frame)`.
- **Now:** it carries the outer frame's judgement. For a page backdrop over the frame, that is e.g. `covered by div`, or a named dialog with an outer-frame close ref.

`DECISIONS.md` records this as "named by that frame". The PR Scope line, however, says "the cover wording (#2) are unchanged". No test pins either wording.

*Suggested fix:* add one clause to the PR Scope: "a cover from a frame around the element's is now named by that frame".

No new issues.
