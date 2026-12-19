# #72 — Probe + t_abx.py: assert KeyboardEvent.location == 1 on modifier keydowns (TELLS C13)

- **Goal**: the integration harness proves tell C13 is closed. The probe page logs `KeyboardEvent.location` for every
  key event, and `t_abx.py` gates on it: every left Shift/Meta/Control/Alt keydown and keyup abx sends reports
  `location == 1`, every other key `location == 0`. `abx press` with all four modifiers is exercised so Meta, Control
  and Alt are covered, not only Shift (from `type`) and Meta (from `type --clear`).
- **Out of scope**: abx's key-event code (the fix already exists in `abx/abx/human.py`, unit-tested by
  `test_focus.py::test_left_modifiers_carry_location_1`); right-hand modifiers (abx never sends them); other TELLS rows.
- **Done when / proof**: (1) red: the new `t_abx.py` check FAILs on the unchanged probe (no `loc` field logged);
  (2) green: with the probe change it PASSes in an integration run, its detail listing the modifier keys seen with
  their locations; (3) the check can fail on a real regression: with the `location: 1` line in `human.py`
  temporarily removed (not committed), the same check FAILs; (4) unit suite green; tests diff after the tests commit
  only adds lines. TELLS C13 status moves from TODO to TESTED locally.
- **Tier**: small (test harness + probe page only; no abx behaviour change, no new CDP method).
