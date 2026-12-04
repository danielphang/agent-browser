# Issue #70 — t_abx.py: gate on click offset from centre (TELLS C3)

- **Goal**: a regression where abx clicks the exact centre of an element (or the same relative point every time, or
  outside the inner 60% of the box) makes `stealth-check/t_abx.py` FAIL. Today the only integration signal is one
  INFO line (`gating=False`) for a single click, so such a regression passes the run. Once gated, TELLS C3 /
  `beh.click.centred` is marked TESTED.
- **Out of scope**: abx's click-point logic itself (`abx/abx/human.py`, `page.py`) — unchanged; other TELLS rows;
  real websites.
- **Done when / proof**:
  1. `t_abx.py` has a gating check over every click the probe logged in the run: each offset inside the inner 60%
     of the clicked element's box (with a 1 px rounding allowance), clicks not at the centre, offsets not all the same.
  2. Red: the same `t_abx.py` against a temporarily mutated abx whose `click_point` returns the exact centre FAILs
     that check (mutation never committed; saved as `r1-coder/red.txt`).
  3. Green: unmodified branch passes the check in a full integration run (`r1-coder/integration.txt`).
  4. Unit suite green; TELLS.md C3 and `beh.click.centred` say TESTED.
- **Tier**: small (test harness + docs only; no abx code, no CDP method, no real site).
