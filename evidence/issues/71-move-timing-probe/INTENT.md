# #71 — Probe + t_abx.py: check mouse-move timing and path shape (TELLS C9, C2 linearity)

**Goal.** The integration harness can see what a detector sees about the pointer before each click: when each move
arrived and where. `stealth-check/www/probe.js` logs every raw move (timestamp + position, coalesced moves included)
between the previous mouseup and each mousedown; `t_abx.py` turns that into interval median/sd, burst fraction,
bow (distance from the straight chord) and step-length variation, and gates on them for every abx click. Today C9
and C2 linearity are only unit-tested against `human.mouse_path`, not against what Chrome actually delivers.

**Out of scope.** No change to abx itself (`abx/abx/*.py`), no new CDP method in abx, no change to existing checks or
their thresholds, no real websites. TELLS rows other than C2/C9 (PR #69 reconciles the status column; this PR only
touches the C2 and C9 rows).

**Done when / proof.**
1. Unit: `abx/tests/test_movestats.py` — abx's own paths (`human.mouse_path`, many seeds) pass the gate; a
   Playwright-style `mouse.move(steps=n)` burst, a straight line with human timing, and constant intervals fail it.
2. Integration (`stealth-check/t_abx.py`, lane A): new checks
   "probe: mouse-move intervals jittered, no burst (C9)" and "probe: pointer path curved, eased (C2 linear, C9)" PASS
   for every abx click, and the negative control "probe control: raw CDP straight-line burst -> C9/C2 flagged" PASSES
   (the gate can fail). Raw run saved to `r1-coder/integration.txt` with the copied probe log.
3. `git diff <tests-commit> -- abx/tests stealth-check/t_abx.py` saved; added lines only.

**Tier.** small (harness + probe only, one new pure module; easy to undo). Coder writes the failing tests first.
