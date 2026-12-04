# #76 — C10 check should gate on each command's first mousemove

**Goal.** The integration check "probe: never a mousemove at (0,0) (C10)" catches the regression it is named for:
abx losing its persisted pointer and starting a path at the top-left corner. Today it only counts moves at exactly
(0,0); `Page.move_to` never dispatches a path's start point, so a path starting at (0,0) produces no such move and
the check would still pass. After the change the probe records every burst of pointer moves (a pause starts a new
burst, so each command starts one) with its first and last point, and t_abx.py requires each burst to start where
the previous one ended (the persisted pointer) and away from the corner.

**Out of scope.** abx itself (page.py / cli.py pointer code) — it is believed correct; this is a test-strength
issue. Other probe checks. Real websites.

**Done when / proof.**
1. Reproduction of the hole: with abx mutated so each command starts from (0,0) (`Tab.mouse` forced to (0,0) on
   attach, local, never committed), main's check PASSES (the hole) — `r1-coder/repro-main-mutated.txt`.
2. Red: the new check FAILS on that same mutation — `r1-coder/red.txt`.
3. Green: the new check PASSES on unmodified abx — `r1-coder/integration.txt`; unit suite green.

**Tier.** small (stealth-check probe + one integration check; no abx code, no CDP method).
