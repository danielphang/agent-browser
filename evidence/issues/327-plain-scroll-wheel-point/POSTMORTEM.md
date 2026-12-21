# #327 postmortem: PR #427 left as a draft at the loop cap

## What happened
The fix moves a plain `scroll`'s wheel point away from main's random central point when a hit test there does not find
the page's own content. The issue's proof holds: bigpanel.html scrolls the page 3000 px and midfield.html keeps 12
(`r3-verifier/compare.txt`). Every verifier round then found overlay layouts where main's point scrolls the modal and
the branch's new point scrolls the page behind it, with `scroll` printing `ok`:

| round | layouts worse than main | evidence |
|---|---|---|
| r1 | a quirks page, modals in shadow roots, an overlay with no `aria-modal` | `r1-verifier/verdict.json` |
| r2 | a modal in an absolute overlay over a page with no scroll lock, with and without `aria-modal` | `r2-verifier/compare.txt` |
| r3 | the same absolute overlay 1 px or 48 px below the top, no `aria-modal` (V327R3-1) | `r3-verifier/compare.txt` |

Each fix wave widened the modal test in `WHEEL_JS` to the layouts the last round named. DECISIONS.md's rf2 entry
listed the r3 layout as an unmeasured cost before the r3 verifier measured it.

## Earliest stage at fault
Intake. `INTENT.md` picked tier *small*, though SKILL.md puts input behaviour at tier *high*, and a wheel point is
input behaviour. Tier *high* asks for a design note reviewed before code. A negative-case list in that note (overlays,
modals, wrappers, quirks pages) would have put these layouts in front of the coder in round 1.

## What the gate let through
The r1 coder's regression run compared main and the branch on main's t_abx checks, the issue's pages, longform.html,
panes.html and the coder's own light-DOM modal pages (`r1-coder/regression-main-vs-branch.txt`). It had no overlay in a
shadow root, in an absolute box or with no `aria-modal`. The coder gate passed it, and the overlay layouts reached the verifier one
round at a time.

## Premise to test before the next attempt
All three fixes share one premise: that a hit test at a grid point can tell the page's own content from an overlay.
Each round's overlay broke a new form of that test. The next attempt should test the premise directly before writing
code that assumes it. A guess, not measured: leave main's point only when the scroll box hit at main's point sits in the
page's normal flow, in no fixed or absolute box, so any overlay keeps main's behaviour.

## Rule that would have stopped it
A change to where abx wheels or clicks that can leave main's point is tier *high*. Its design note lists the overlay
and modal layouts above as negative cases, and the r1 coder's main-vs-branch run covers each of them.

## State left behind
- PR #427 is a draft on `issue/327-plain-scroll-wheel-point` at the commit that adds this file.
- `origin/main` 995b2111 conflicts with the branch in `stealth-check/t_abx.py` (#361 also adds checks 278 to 281).
- Burn-down step 2 applies: retry #327 only as tier *high* with a reviewed negative-case design note.
