# #76 — C10 check should gate on each command's first mousemove

**Goal.** The integration check "probe: never a mousemove at (0,0) (C10)" catches the regression it is named for:
abx losing its persisted pointer and starting a path at the top-left corner. Today it only counts moves at exactly
(0,0); `Page.move_to` never dispatches a path's start point, so a path starting at (0,0) produces no such move and
the check would still pass. After the change the probe records every burst of pointer moves (a pause starts a new
burst, so each command starts one) with its first and last point, and t_abx.py requires each burst to start where
the previous one ended (the persisted pointer) and away from the corner.

**Out of scope.** abx itself (page.py / cli.py pointer code) — it is believed correct; this is a test-strength
issue. Other probe checks. Real websites.

**Done when / proof.** (Done-when 1 amended in fix wave rf2 after verifier finding V1; see the note below.)
1. Reproduction of the hole: with abx mutated so the persisted pointer is lost (mutation B: `Tab.mouse=None` on
   every attach, so each command starts from a fresh random point; local, never committed), main's check PASSES (the
   hole) — `r1-coder/repro-main-mutated-b.txt`, confirmed independently in `r2-verifier/main-mutB.txt`.
2. Red: the new check FAILS on mutation B — `r1-coder/red-b.txt`, `r2-verifier/branch-mutB.txt` — and also on
   mutation A (`Tab.mouse` forced to (0,0) on every attach) — `r1-coder/red-a.txt`, `r2-verifier/branch-mutA.txt`.
3. Green: the new check PASSES on unmodified abx — `r1-coder/integration.txt`; unit suite green.

Note on the original Done-when 1: it said main's check PASSES with `Tab.mouse` forced to (0,0) (mutation A). That
is wrong: main FAILs mutation A, because the first dispatched step is under 1 px from the corner and
`MouseEvent.clientX/Y` are integers, so it reads as (0,0) or (-1,0) (`r1-coder/repro-main-mutated.txt`,
`r2-verifier/main-mutA.txt`). The hole is a pointer that is not persisted at all (mutation B), not an exact reset.

**Tier.** small (stealth-check probe + one integration check; no abx code, no CDP method).
